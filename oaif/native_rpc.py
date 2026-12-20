"""Request/response slices: a gRPC unary call, a GraphQL scalar, an MCP read-only resource, an A2A JSON-RPC task exchange.

This module owns 4 of the 50 native profiles: grpc_unary_u32, graphql_scalar_u32, mcp_resource_u32, a2a_jsonrpc_u32.

A pass here is a reference-implementation observation made on the host. It is not an
independent, interoperability, hardware or approval claim.
"""

from __future__ import annotations
from pathlib import Path
import re
import tempfile
from .contract import canonical, fail
from .wire import PROFILE_VERSION, checked_value
from .native_ceremony import BROKEN_PROBE, _exchange_slice, _executor, _result, check_plan


def _mcp_server(name):
    """Build the SDK's high-level server object under whichever MCP major is installed.

    mcp 2 renamed ``FastMCP`` to ``MCPServer`` and moved it to ``mcp.server.mcpserver``, leaving the
    1.x module path as a stub. Registering one static read-only resource is the same call on both
    classes, so the major decides only which name is imported. An absent SDK is reported by the
    first import, which is the campaign's own missing-dependency signal; the 1.x path is not tried
    when ``mcp`` itself is missing, because there the second import would only rename the finding.
    """
    try:
        from mcp.server.mcpserver import MCPServer
    except ModuleNotFoundError as err:
        if err.name not in ("mcp.server.mcpserver", "mcp.server.mcpserver.server"):
            raise
        from mcp.server.fastmcp import FastMCP
        return FastMCP(name)
    return MCPServer(name)

def mcp_resource(contract,p,value):
    """Construct a read-only SDK resource provider; no tools, server socket or remote authorization."""
    p=check_plan(contract,p,"mcp_resource_u32");n=checked_value(contract,p,value)
    uri="oaif://review/"+p["contract"]["sha256"]+"/"+p["member"]
    server=_mcp_server("OAIF synthetic observation")
    @server.resource(uri,mime_type="application/json")
    def observation():
        return canonical(_result(contract,p,n)).decode("utf-8")
    return server,uri

GRPC_PROTO=(
    'syntax = "proto3";\n'
    "package oaif.review;\n"
    "message ObservationRequest { uint32 value = 1; }\n"
    "message ObservationReply { uint32 value = 1; }\n"
    "service Observation { rpc Read (ObservationRequest) returns (ObservationReply); }\n")

def grpc_unary_u32(contract,p,value):
    """Compile the source-authored service, serve it on loopback and call it once.

    Stubs are generated at exercise time so the exchange runs through the pinned
    gRPC transport and protobuf runtime, not an OAIF-authored frame.
    """
    import sys
    p=check_plan(contract,p,"grpc_unary_u32");n=checked_value(contract,p,value)
    with tempfile.TemporaryDirectory() as td:
        root=Path(td)
        (root/"observation.proto").write_text(GRPC_PROTO,encoding="utf-8")
        from grpc_tools import protoc
        if protoc.main(["oaif","-I",str(root),"--python_out="+str(root),
                        "--grpc_python_out="+str(root),str(root/"observation.proto")])!=0:
            fail("native","gRPC service code generation failed")
        import grpc
        sys.path.insert(0,str(root))
        try:
            import observation_pb2 as pb2,observation_pb2_grpc as pb2g
            class Service(pb2g.ObservationServicer):
                def Read(self,request,context):
                    return pb2.ObservationReply(value=request.value)
            server=grpc.server(_executor())
            pb2g.add_ObservationServicer_to_server(Service(),server)
            # Bind whatever port the transport reserves instead of probing one: a probed number is
            # released the moment the probe closes, so another process can claim it before here.
            bound=server.add_insecure_port("127.0.0.1:0")
            if not bound:fail("native","gRPC refused a loopback bind")
            server.start()
            try:
                with grpc.insecure_channel("127.0.0.1:%d"%bound) as channel:
                    grpc.channel_ready_future(channel).result(timeout=10)
                    reply=pb2g.ObservationStub(channel).Read(
                        pb2.ObservationRequest(value=n),timeout=10)
                    if reply.value!=n:fail("native","gRPC reply differs")
                    return _result(contract,p,reply.value)
            finally:
                server.stop(0)
        finally:
            sys.path.remove(str(root))
            for name in ("observation_pb2","observation_pb2_grpc"):
                sys.modules.pop(name,None)

def _canonical_decimal_scalar():
    from graphql import GraphQLScalarType
    def serialize(value):
        if type(value) is not int or not 0<=value<=0xffffffff:
            raise TypeError("value outside the OAIF uint32 domain")
        return str(value)
    def parse_value(value):
        if not isinstance(value,str) or not re.fullmatch(r"0|[1-9][0-9]{0,9}",value):
            raise TypeError("expected a canonical unsigned decimal token")
        number=int(value)
        if number>0xffffffff:raise TypeError("value outside the OAIF uint32 domain")
        return number
    def parse_literal(node,_visited=None):
        return parse_value(node.value)
    return GraphQLScalarType("OaifUint32",description="OAIF uint32 as canonical decimal",
                             serialize=serialize,parse_value=parse_value,
                             parse_literal=parse_literal)

def graphql_scalar_u32(contract,p,value):
    """Execute a real GraphQL document against a schema carrying the uint32 domain."""
    p=check_plan(contract,p,"graphql_scalar_u32");n=checked_value(contract,p,value)
    from graphql import GraphQLField,GraphQLObjectType,GraphQLSchema,graphql_sync
    scalar=_canonical_decimal_scalar()
    observation=GraphQLObjectType("Observation",lambda:{"count":GraphQLField(scalar)})
    query=GraphQLObjectType("Query",lambda:{"observation":GraphQLField(observation)})
    schema=GraphQLSchema(query,types=[observation,scalar])
    result=graphql_sync(schema,"{ observation { count } }",root_value={"observation":{"count":n}})
    if result.errors:fail("native","GraphQL execution error: %s"%result.errors[0].message)
    returned=result.data["observation"]["count"]
    if returned!=str(n):fail("native","GraphQL projection differs from the observation")
    invalid=graphql_sync(schema,"query($v:OaifUint32!){ observation { count } }",
                         variable_values={"v":"4294967296"},root_value={"observation":{"count":n}})
    if not invalid.errors:fail("native","GraphQL scalar admitted an out-of-domain value")
    return _result(contract,p,int(returned))

_A2A_SDK="1.4.1"
_A2A_CARD_NAME="oaif-review-agent"
_A2A_RPC="/"
_A2A_CARD_PATH="/.well-known/agent-card.json"
_A2A_HOST="oaif.invalid"

def _a2a_card(binding):
    """Build one spec-shaped agent card for the pinned server and the pinned client to agree on."""
    from a2a import types
    from a2a.utils.constants import PROTOCOL_VERSION_1_0
    return types.AgentCard(name=_A2A_CARD_NAME,
        description="Returns one uint32 observation as an artifact through the A2A task lifecycle",
        version=PROFILE_VERSION,
        supported_interfaces=[types.AgentInterface(url="http://"+_A2A_HOST,
            protocol_binding=binding,protocol_version=PROTOCOL_VERSION_1_0)],
        capabilities=types.AgentCapabilities(streaming=True),
        default_input_modes=["text/plain"],default_output_modes=["text/plain"],
        skills=[types.AgentSkill(id="oaif.observation",name="observation",
            description="Echoes the received observation back as an artifact",tags=["oaif"],
            input_modes=["text/plain"],output_modes=["text/plain"])])

def _a2a_executor():
    """The smallest agent that uses the pinned task lifecycle rather than shortcutting it."""
    from a2a.server.agent_execution import AgentExecutor

    class Review(AgentExecutor):
        def __init__(self):
            self.seen=[]

        async def execute(self,context,queue):
            from a2a import types
            from a2a.server.tasks import TaskUpdater
            text=context.get_user_input()
            self.seen.append((context.task_id,context.context_id,text))
            updater=TaskUpdater(queue,context.task_id,context.context_id)
            if context.current_task is None:
                await queue.enqueue_event(types.Task(id=context.task_id,
                    context_id=context.context_id,status=types.TaskStatus(
                        state=types.TaskState.Value("TASK_STATE_SUBMITTED"))))
            await updater.submit()
            await updater.start_work()
            await updater.add_artifact(parts=[types.Part(text=text)],name="observation")
            await updater.complete()

        async def cancel(self,context,queue):
            from a2a.server.tasks import TaskUpdater
            await TaskUpdater(queue,context.task_id,context.context_id).cancel()

    return Review()

def _a2a_transport(app,records):
    """Serve the pinned stack through ASGI so every framed call is counted and no socket exists."""
    import httpx
    inner=httpx.ASGITransport(app=app)

    class Tap(httpx.AsyncBaseTransport):
        async def handle_async_request(self,request):
            records.append((request.method,request.url.host,request.url.path,
                            bytes(request.content)))
            return await inner.handle_async_request(request)

    return Tap()

def _a2a_artifacts(task):
    return [(a.name,[part.text for part in a.parts]) for a in task.artifacts]

async def _a2a_exchange(n):
    """Drive one observation through the pinned A2A client and server and keep the frames."""
    import importlib.metadata
    import json
    import httpx
    from a2a import types
    from a2a.client import ClientConfig, create_client
    from a2a.server.request_handlers import DefaultRequestHandler
    from a2a.server.routes import create_agent_card_routes, create_jsonrpc_routes
    from a2a.server.tasks import InMemoryTaskStore
    from a2a.utils.constants import TransportProtocol
    from starlette.applications import Starlette
    found=importlib.metadata.version("a2a-sdk")
    if found!=_A2A_SDK:
        fail("native","the A2A slice needs the pinned a2a-sdk %s, found %s"%(_A2A_SDK,found))
    text=str(n)
    card=_a2a_card(TransportProtocol.JSONRPC.value)
    agent=_a2a_executor()
    app=Starlette(routes=[*create_agent_card_routes(card),
        *create_jsonrpc_routes(DefaultRequestHandler(agent_executor=agent,
            task_store=InMemoryTaskStore(),agent_card=card),rpc_url=_A2A_RPC)])
    calls=[]
    client=httpx.AsyncClient(transport=_a2a_transport(app,calls),base_url="http://"+_A2A_HOST)
    completed=types.TaskState.Value("TASK_STATE_COMPLETED")
    try:
        session=await create_client(card,client_config=ClientConfig(httpx_client=client,
                                                                    streaming=False))
        async def send(body):
            return [r async for r in session.send_message(types.SendMessageRequest(
                message=types.Message(message_id="oaif-message",
                    role=types.Role.Value("ROLE_USER"),parts=[types.Part(text=body)])))]
        first=await send(text)
        if len(calls)!=1:
            fail("native","the first A2A exchange did not stay on the in-process transport")
        method,host,path,body=calls[0]
        envelope=json.loads(body)
        if (method,path)!=(b"POST".decode(),_A2A_RPC) or host!=_A2A_HOST:
            fail("native","the pinned client addressed the review agent somewhere other than its card")
        if envelope.get("jsonrpc")!="2.0" or envelope.get("method")!="SendMessage" \
                or text not in body.decode():
            fail("native","the observation never reached the wire as an A2A JSON-RPC 2.0 SendMessage")
        if len(first)!=1 or first[0].WhichOneof("payload")!="task":
            fail("native","the pinned server did not answer with an A2A task")
        task=first[0].task
        if task.status.state!=completed:
            fail("native","the review A2A task never reached the completed state")
        if _a2a_artifacts(task)!=[("observation",[text])]:
            fail("native","the A2A artifact differs from the observation")
        if agent.seen!=[(task.id,task.context_id,text)]:
            fail("native","the pinned server never handed the observation to the review agent")
        again=await session.get_task(types.GetTaskRequest(id=task.id))
        if again.id!=task.id or again.status.state!=completed or _a2a_artifacts(again) \
                !=[("observation",[text])]:
            fail("native","A2A tasks/get does not return the review task unchanged")
        second=await send(text)
        other=second[0].task
        if second[0].WhichOneof("payload")!="task" or other.id==task.id \
                or _a2a_artifacts(other)!=[("observation",[text])]:
            fail("native","the A2A task lifecycle is not a repeatable per-request exchange")
        discovery=await client.get(_A2A_CARD_PATH)
        published=discovery.json()
        if discovery.status_code!=200 or published.get("name")!=_A2A_CARD_NAME \
                or published.get("version")!=PROFILE_VERSION:
            fail("native","the pinned server does not publish the agent card its client used")
        interfaces=published.get("supportedInterfaces",[])
        if [i.get("protocolBinding") for i in interfaces]!=[TransportProtocol.JSONRPC.value] \
                or [i.get("url") for i in interfaces]!=["http://"+_A2A_HOST]:
            fail("native","the published agent card does not advertise the review transport")
        before=len(calls)
        rejected=await client.post(_A2A_RPC,json={"jsonrpc":"2.0","id":"oaif-reject",
                                                  "method":"NoSuchMethod"})
        if rejected.json().get("jsonrpc")!="2.0" \
                or rejected.json().get("error",{}).get("code")!=-32601:
            fail("native","the pinned server accepted an unknown A2A JSON-RPC method")
        broken=await client.post(_A2A_RPC,content=b"{",
                                 headers={"content-type":"application/json"})
        if broken.json().get("error",{}).get("code")!=-32700:
            fail("native","the pinned server accepted a truncated JSON-RPC body")
        empty=False
        try:
            await session.send_message(types.SendMessageRequest(
                message=types.Message(message_id="oaif-empty",
                    role=types.Role.Value("ROLE_USER"),parts=[])))
        except BROKEN_PROBE as exc:
            fail("native",f"the empty-parts probe raised {type(exc).__name__}: {exc} before the pinned stack answered")
        except Exception:
            empty=True
        if not empty:
            fail("native","the pinned stack accepted an A2A message carrying no parts")
        if len(calls)<=before:
            fail("native","the refused A2A requests never reached the review server")
        if [c[1] for c in calls].count(_A2A_HOST)!=len(calls) \
                or any(c[2] not in (_A2A_RPC,_A2A_CARD_PATH) for c in calls):
            fail("native","part of the A2A exchange left the pinned in-process transport")
        stranded=False
        try:
            await create_client(_a2a_card("oaif-unbound"),
                                client_config=ClientConfig(httpx_client=client,streaming=False))
        except ValueError:
            stranded=True
        if not stranded:
            fail("native","the pinned client negotiated a transport the agent does not serve")
    finally:
        await client.aclose()

def _a2a_observation_exchange(n):
    """Run the async A2A exchange from the synchronous slice, importing asyncio only for this."""
    import asyncio
    asyncio.run(_a2a_exchange(n))

def a2a_jsonrpc_u32(contract,p,value):
    """Carry one observation through the pinned A2A JSON-RPC server and client inside one process."""
    return _exchange_slice(contract,p,value,"a2a_jsonrpc_u32")
