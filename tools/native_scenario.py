"""ASAM OpenSCENARIO slice: one scenario document built, serialised and re-read by the pinned generator.

This module owns 1 of the 50 native profiles: openscenario_u32.

A pass here is a reference-implementation observation made on the host. It is not an
independent, interoperability, hardware or approval claim.
"""

from __future__ import annotations
from oaif.contract import fail
from tools.native_ceremony import _exchange_slice
from tools.native_evidence import measured


_SCENARIOGEN="0.16.7"

def _scenariogeneration_pinned():
    """Refuse any scenariogeneration other than the pinned OpenSCENARIO model."""
    import importlib.metadata as metadata
    found=metadata.version("scenariogeneration")
    if found!=_SCENARIOGEN:
        fail("native",f"scenariogeneration {_SCENARIOGEN} is the pinned OpenSCENARIO model, found {found}")

def _openscenario_exchange(n):
    """Carry one observation through the pinned OpenSCENARIO authoring model, its bundled schemas and its OpenDRIVE road model."""
    _scenariogeneration_pinned()
    import os
    import shutil
    import tempfile
    import warnings
    import xml.etree.ElementTree as ET
    from scenariogeneration import xosc,xodr
    from scenariogeneration.xodr import geometry as geom,lane as ln

    # --- the pinned enumeration tables the reviewed document is written from ---
    if (xosc.XMLNS,xosc.XSI)!=("http://www.w3.org/2001/XMLSchema-instance","OpenScenario.xsd"):
        fail("native",f"the pinned namespace pair is now {(xosc.XMLNS,xosc.XSI)} rather than the reviewed instance namespace and the OpenScenario.xsd hint")
    for name,count in (("VehicleCategory",10),("Rule",6),("ConditionEdge",4),("MiscObjectCategory",17),
                       ("ParameterType",8),("DynamicsShapes",4),("PrecipitationType",3),("Priority",4),
                       ("PedestrianCategory",3),("ReferenceContext",2),("CoordinateSystem",5),("Role",8)):
        table=[m for m in getattr(xosc,name) if not m.startswith("_")] if False else [m for m in dir(getattr(xosc,name)) if not m.startswith("_")]
        if len(table)!=count:
            fail("native",f"the pinned {name} table now holds {len(table)} members {sorted(table)} rather than the reviewed {count}")
    if "grafficIsland" not in dir(xosc.MiscObjectCategory):
        fail("native",f"the misc-object table now reports {sorted(m for m in dir(xosc.MiscObjectCategory) if not m.startswith('_'))}; the reviewed table carries the upstream misspelling grafficIsland where the standard says trafficIsland and the slice text quotes it")
    if xosc.convert_bool(True) is not True:
        fail("native",f"the reviewed boolean helper now reports {xosc.convert_bool(True)!r} for True; it was measured to hand back the python bool rather than the lowercase string its name promises")
    if xosc.convert_float(3.5)!=3.5 or xosc.convert_int(7)!=7:
        fail("native","the reviewed numeric coercion helpers no longer return the value they were given")

    # --- the OpenDRIVE road the scenario is placed on ---
    pv=geom.PlanView();pv.add_geometry(geom.Line(50));pv.add_geometry(geom.Arc(0.01,40))
    section=ln.LaneSection(0,ln.Lane(lane_type=ln.LaneType.none))
    for side,width in (("left",3.6),("right",3.6)):
        rec=ln.Lane(lane_type=ln.LaneType.driving);rec.add_lane_width(width)
        getattr(section,"add_"+side+"_lane")(rec)
    lanes=ln.Lanes();lanes.add_lanesection(section)
    road=xodr.Road(0,pv,lanes,name="oaifroad")
    doc=xodr.OpenDrive("oaifroad");doc.add_road(road)
    bare=doc.get_element()
    if len(list(bare.find("road").find("planView")))!=0:
        fail("native",f"an unadjusted plan view now serialises {len(list(bare.find('road').find('planView')))} geometry records; the reviewed model emits none because the geometries are only stitched by adjust_roads_and_lanes")
    doc.adjust_roads_and_lanes()
    root=doc.get_element()
    geoms=list(root.find("road").find("planView"))
    if [g.tag for g in geoms]!=["geometry","geometry"]:
        fail("native",f"the adjusted plan view now yields {[g.tag for g in geoms]} rather than the reviewed two geometry records")
    if [dict(g.attrib) for g in geoms]!=[{"s":"0","x":"0","y":"0","hdg":"0","length":"50"},{"s":"50","x":"50.0","y":"0.0","hdg":"0","length":"40.0"}]:
        fail("native",f"the stitched geometry records now read {[dict(g.attrib) for g in geoms]}; the reviewed pair starts the arc at the line end with the integer line length kept bare and the arc coordinates widened")
    if root.find("road").attrib.get("length")!="90.0":
        fail("native",f"the road length attribute now reports {root.find('road').attrib.get('length')!r} rather than the reviewed 90.0 summed from the two geometries")
    if len(list(root.find("road").find("lanes").iter("width")))!=4:
        fail("native",f"two lanes given one width each now serialise {len(list(root.find('road').find('lanes').iter('width')))} width records; the reviewed model emits a zero polynomial for the constructor defaults beside the requested one, so the count is four")
    if ET.tostring(root.find("road").find("lanes").find("laneSection").find("center"),encoding="unicode")!="<center><lane id=\"0\" type=\"none\" level=\"false\" /></center>":
        fail("native","the centre lane no longer dissects to the reviewed id, none type and false level attributes")
    if [c.tag for c in root]!=["header","road"]:
        fail("native",f"the road document root now carries {[c.tag for c in root]} rather than the reviewed header and road children")
    unitless=xodr.Signal(20,-3,"DE","1000001",value=60)
    signal_refusal=None
    try:
        signal_refusal=f"accepted as {ET.tostring(unitless.get_element(),encoding='utf-8')!r}"
    except Exception as err:
        signal_refusal=str(err)
    if signal_refusal!="If value is set for a signal, unit has to be added aswell":
        fail("native",f"a signal value without a unit now reports {signal_refusal!r}; the reviewed refusal text is pinned upstream spelling and needs re-measurement")
    road.add_signal(xodr.Signal(20,-3,"DE","1000001",value=60,unit="km/h"))
    if len(list(doc.get_element().find("road").find("signals")))!=1:
        fail("native","the accepted signal with its unit no longer lands as one signal record under the road")

    # --- the scenario document carrying the observation ---
    def build(minor=2):
        params=xosc.ParameterDeclarations()
        params.add_parameter(xosc.Parameter("oaif_observation",xosc.ParameterType.double,str(n)))
        box=xosc.BoundingBox(1.8,4.5,1.5,1.0,0.0,0.75)
        axle=xosc.Axle(0.5,0.68,1.6,2.9,0.4)
        ego=xosc.Vehicle("ego_vehicle",xosc.VehicleCategory.car,box,axle,axle,50.0,9.8,19.6,mass=1200.0)
        ego.add_property("object_id","ego")
        tgt=xosc.Vehicle("target_vehicle",xosc.VehicleCategory.truck,box,axle,axle,50.0,9.8,19.6)
        ents=xosc.Entities()
        ents.add_scenario_object("ego_vehicle",ego)
        ents.add_scenario_object("target_vehicle",tgt)
        init=xosc.Init()
        init.add_init_action("ego_vehicle",xosc.TeleportAction(xosc.WorldPosition(x=n,y=0,z=0,h=0)))
        start=xosc.ValueTrigger("startt",0,xosc.ConditionEdge.rising,xosc.SimulationTimeCondition(0.0,xosc.Rule.greaterThan))
        stop=xosc.ValueTrigger("stopt",0,xosc.ConditionEdge.falling,xosc.SimulationTimeCondition(float(n),xosc.Rule.greaterThan),"stop")
        act=xosc.Act("mainact",start,stop)
        group=xosc.ManeuverGroup("mg",1,False);group.add_actor("ego_vehicle")
        maneuver=xosc.Maneuver("man1")
        event=xosc.Event("ev1",xosc.Priority.overwrite,1)
        event.add_trigger(start)
        event.add_action("keepdist",xosc.LongitudinalDistanceAction("target_vehicle",True,True,None,None,None,float(n)))
        maneuver.add_event(event);group.add_maneuver(maneuver);act.add_maneuver_group(group)
        board=xosc.StoryBoard(init);board.add_act(act)
        network=xosc.RoadNetwork("oaif.xodr","oaif.db")
        network.add_used_area_position(xosc.WorldPosition(0,0,0))
        network.add_used_area_position(xosc.WorldPosition(n,10,0))
        return xosc.Scenario("oaif scenario","OAIF",params,ents,board,network,xosc.Catalog(),osc_minor_version=minor)

    scene=build()
    head=scene.get_element()
    if head.tag!="OpenSCENARIO":
        fail("native",f"the document root is now tagged {head.tag!r} rather than the reviewed OpenSCENARIO")
    if [c.tag for c in head]!=["FileHeader","ParameterDeclarations","CatalogLocations","RoadNetwork","Entities","Storyboard"]:
        fail("native",f"the document now opens with {[c.tag for c in head]} rather than the reviewed six sections in order")
    header=dict(head.find("FileHeader").attrib);header.pop("date",None)
    if header!={"description":"oaif scenario","author":"OAIF","revMajor":"1","revMinor":"2"}:
        fail("native",f"the file header now reads {header} rather than the reviewed description, author and 1.2 revision pair")
    declaration=head.find("ParameterDeclarations").find("ParameterDeclaration").attrib
    if dict(declaration)!={"name":"oaif_observation","parameterType":"double","value":str(n)}:
        fail("native",f"the observation is declared as {dict(declaration)} rather than a double carrying {n} verbatim")
    if len(list(head.iter()))!=70:
        fail("native",f"the document now holds {len(list(head.iter()))} elements rather than the reviewed seventy")
    encoded=ET.tostring(head,encoding="utf-8")
    if not encoded.startswith(b"<OpenSCENARIO ") or b'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"' not in encoded:
        fail("native",f"the serialised root now starts {encoded[:78]!r}; the reviewed element writer emits no XML declaration and carries the instance namespace as a literal xmlns:xsi attribute on the root")
    if b"oaif.xodr" not in encoded:
        fail("native","the serialised document no longer names the road file it was built on")
    position=head.find("Storyboard").find("Init").find("Actions").find("Private").find("PrivateAction").find("TeleportAction").find("Position").find("WorldPosition").attrib
    if position["x"]!=f"{float(n)}":
        fail("native",f"the observation is placed at x={position['x']!r}; the reviewed model widens the integer to a float rather than keeping the decimal text")
    if head.find("Entities").find("ScenarioObject").attrib!={"name":"ego_vehicle"}:
        fail("native",f"the first scenario object now carries {head.find('Entities').find('ScenarioObject').attrib} rather than the reviewed entity name")
    vehicle=head.find("Entities").find("ScenarioObject").find("Vehicle")
    if dict(vehicle.attrib)!={"name":"ego_vehicle","vehicleCategory":"car","mass":"1200.0"}:
        fail("native",f"the vehicle now serialises {dict(vehicle.attrib)} rather than the reviewed name, car category and mass")
    if [c.tag for c in vehicle]!=["BoundingBox","Performance","Axles","Properties"]:
        fail("native",f"the vehicle children are now {[c.tag for c in vehicle]} rather than the reviewed four sections in that order, since a vehicle carrying no parameter still emits no declaration record")
    if [c.tag for c in vehicle.find("Axles")]!=["FrontAxle","RearAxle"]:
        fail("native",f"the axle pair now serialises {[c.tag for c in vehicle.find('Axles')]} rather than the reviewed front and rear tags")
    standalone=xosc.Axle(0.5,0.68,1.6,2.9,0.4).get_element()
    if standalone.tag!="AdditionalAxle":
        fail("native",f"an axle serialised outside a vehicle now takes the tag {standalone.tag!r}; the reviewed model emits AdditionalAxle and only the vehicle wrapper renames it to front and rear")
    if dict(vehicle.find("Performance").attrib)!={"maxSpeed":"50.0","maxDeceleration":"19.6","maxAcceleration":"9.8"}:
        fail("native",f"the performance record now reads {dict(vehicle.find('Performance').attrib)}; the reviewed attribute order is speed, deceleration, acceleration although the constructor takes them in another order")
    if ET.tostring(xosc.AbsoluteSpeed(n).get_element(),encoding="unicode")!="<FinalSpeed><AbsoluteSpeed value=\"%d\" /></FinalSpeed>"%n:
        fail("native",f"the absolute speed element now serialises {ET.tostring(xosc.AbsoluteSpeed(n).get_element(),encoding='unicode')} rather than the reviewed wrapper keeping the observation as integer text")
    sped=xosc.AbsoluteSpeedAction(n,xosc.TransitionDynamics(xosc.DynamicsShapes.step,xosc.DynamicsDimension.time,1.0)).get_element()
    if sped.find("LongitudinalAction").find("SpeedAction").find("SpeedActionTarget").find("AbsoluteTargetSpeed").attrib["value"]!=f"{float(n)}":
        fail("native",f"the speed action target now reads {sped.find('LongitudinalAction').find('SpeedAction').find('SpeedActionTarget').find('AbsoluteTargetSpeed').attrib} where the reviewed action widens the same value the bare element keeps whole")
    env=xosc.Environment("oaifenv",timeofday=xosc.TimeOfDay(False,2024,6,1,10,30,0),
                         weather=xosc.Weather(cloudstate=xosc.FractionalCloudCover.zeroOktas,
                                               sun=xosc.Sun(0.9,1.2,0.7),fog=xosc.Fog(50),
                                               precipitation=xosc.Precipitation(xosc.PrecipitationType.rain,0.3),
                                               wind=xosc.Wind(90.0,4.0)),
                         roadcondition=xosc.RoadCondition(0.8))
    environ=env.get_element()
    if [e.tag for e in head.iter() if e.tag=="Environment"]:
        fail("native","the scenario writer now emits an Environment record; the reviewed model builds the element on its own but Scenario has no environment argument and serialises none of it, so the six-section shape above is what a written scenario holds")
    if [c.tag for c in environ]!=["TimeOfDay","Weather","RoadCondition"]:
        fail("native",f"the environment now serialises {[c.tag for c in environ]} rather than the reviewed time of day, weather and road condition")
    if environ.find("TimeOfDay").attrib["dateTime"]!="2024-06-01T10:30:00":
        fail("native",f"the date-time is now {environ.find('TimeOfDay').attrib.get('dateTime')!r} rather than the reviewed assembled instant")
    if dict(environ.find("Weather").find("Sun").attrib)!={"azimuth":"1.2","illuminance":"0.9","elevation":"0.7"}:
        fail("native",f"the sun record now reads {dict(environ.find('Weather').find('Sun').attrib)}; the reviewed attribute order is azimuth, illuminance, elevation while the constructor is called intensity, azimuth, elevation")
    if environ.find("Weather").find("Fog").attrib["visualRange"]!="50":
        fail("native",f"the fog range is now {environ.find('Weather').find('Fog').attrib['visualRange']!r}; the reviewed model keeps the integer it was handed")
    if dict(environ.find("Weather").find("Precipitation").attrib)!={"precipitationType":"rain","precipitationIntensity":"0.3"}:
        fail("native",f"the precipitation record now reads {dict(environ.find('Weather').find('Precipitation').attrib)} rather than the reviewed type and intensity pair")
    network=head.find("RoadNetwork")
    if [c.tag for c in network]!=["LogicFile","SceneGraphFile","UsedArea"]:
        fail("native",f"the road network now serialises {[c.tag for c in network]} rather than the reviewed logic file, scene graph and used area")
    if len(list(network.find("UsedArea")))!=2:
        fail("native",f"the used area now holds {len(list(network.find('UsedArea')))} positions rather than the reviewed pair")
    trigger=[e for e in head.iter() if e.tag=="StartTrigger"][0]
    if trigger.find("ConditionGroup").find("Condition").attrib["conditionEdge"]!="rising":
        fail("native","the start trigger no longer dissects to the rising edge it was built with")
    if [e.tag for e in head.iter() if e.tag=="StopTrigger"]:
        if len([e for e in head.iter() if e.tag=="StopTrigger"])!=2:
            fail("native",f"the document now carries {len([e for e in head.iter() if e.tag=='StopTrigger'])} stop triggers rather than the reviewed pair")
    event_el=[e for e in head.iter() if e.tag=="Event"][0]
    if dict(event_el.attrib)!={"name":"ev1","priority":"overwrite","maximumExecutionCount":"1"}:
        fail("native",f"the event now serialises {dict(event_el.attrib)} rather than the reviewed name, overwrite priority and execution count")
    action_el=[e for e in head.iter() if e.tag=="LongitudinalDistanceAction"][0]
    if dict(action_el.attrib)!={"entityRef":"target_vehicle","freespace":"true","continuous":"true","distance":f"{float(n)}","coordinateSystem":"entity","displacement":"any"}:
        fail("native",f"the distance action now reads {dict(action_el.attrib)} rather than the reviewed defaults with the observation as its distance")

    # --- the bundled ASAM schemas ---
    sdir=os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(xosc.__file__)))),"schemas")
    if not os.path.isdir(sdir):
        fail("native",f"the pinned model no longer ships its schema directory at {sdir}; the reviewed wheel carries the ASAM schemas beside the package")
    sizes={f:os.path.getsize(os.path.join(sdir,f)) for f in os.listdir(sdir)}
    if sizes.get("OpenSCENARIO_1_2.xsd")!=102004 or sizes.get("OpenSCENARIO_1_3_1.xsd")!=106215:
        fail("native",f"the bundled OpenSCENARIO schemas now measure {sizes.get('OpenSCENARIO_1_2.xsd')} and {sizes.get('OpenSCENARIO_1_3_1.xsd')} octets rather than the reviewed 102004 and 106215")
    if sorted(f for f in sizes if f.startswith("opendrive_"))!=["opendrive_17_core.xsd","opendrive_17_junction.xsd","opendrive_17_lane.xsd","opendrive_17_object.xsd","opendrive_17_railroad.xsd","opendrive_17_road.xsd","opendrive_17_signal.xsd"]:
        fail("native",f"the bundled OpenDRIVE schema set is now {sorted(f for f in sizes if f.startswith('opendrive_'))} rather than the reviewed seven core, junction, lane, object, railroad, road and signal files")
    if xosc.validate_schema(ET.ElementTree(ET.fromstring(encoded))) is not True:
        fail("native","the pinned validator no longer accepts the document the reviewed model just serialised")
    tampered=ET.fromstring(encoded.decode().replace('rule="greaterThan"','rule="nope"'))
    if xosc.validate_schema(ET.ElementTree(tampered)) is not False:
        fail("native","the pinned validator accepts a condition rule name the schema does not declare")
    stripped=ET.fromstring(encoded.decode())
    stripped.remove(stripped.find("Entities"))
    if xosc.validate_schema(ET.ElementTree(stripped)) is not False:
        fail("native","the pinned validator accepts a document with the entity section removed")
    later=ET.fromstring(encoded.decode().replace('revMinor="2"','revMinor="4"'))
    gate=None
    try:
        gate=f"accepted as {xosc.validate_schema(ET.ElementTree(later))}"
    except ValueError as err:
        gate=str(err)
    if gate!="OpenSCENARIO version 1.4 does not exist in the schema files provided.":
        fail("native",f"an unlisted revision now reports {gate!r} rather than the reviewed refusal naming the schema files")

    # --- file round trip ---
    work=tempfile.mkdtemp()
    try:
        path=os.path.join(work,"oaif.xosc")
        scene.write_xml(path)
        raw=open(path,"rb").read()
        if not raw.startswith(b"<?xml version='1.0' encoding='utf-8'?>\n"):
            fail("native",f"the written document now starts {raw[:38]!r} rather than the reviewed declaration line the file writer adds")
        if len(raw)<=len(encoded):
            fail("native",f"the written file is {len(raw)} octets against {len(encoded)} in memory; the reviewed pretty-printed file is larger than the compact tree")
        again=ET.parse(path).getroot()
        if len(list(again.iter()))!=len(list(head.iter())):
            fail("native",f"the re-parsed document holds {len(list(again.iter()))} elements against the {len(list(head.iter()))} that were written")
        if again.find("ParameterDeclarations").find("ParameterDeclaration").attrib["value"]!=str(n):
            fail("native","the observation read back from the written file is not the value that was put in")
        roundtrip=xosc.Scenario.parse(again)
        rear=ET.tostring(roundtrip.get_element(),encoding="utf-8")
        if len(rear)!=len(encoded):
            fail("native",f"the dissected scenario re-serialises to {len(rear)} octets against the {len(encoded)} it was parsed from")
        if (roundtrip.version_major,roundtrip.version_minor)!=(1,2):
            fail("native",f"the dissected scenario reports version {roundtrip.version_major}.{roundtrip.version_minor} rather than the reviewed 1.2")
        if len(list(roundtrip.entities.get_element().iter("ScenarioObject")))!=2:
            fail("native","the dissected scenario no longer reports the reviewed pair of scenario objects")
        if (scene.version_major,scene.version_minor)!=(1,2) or not scene.isVersion(1,2) or not scene.isVersionEqLarger(1,2) or not scene.isVersionEqLess(1,2):
            fail("native","the reviewed version predicates no longer agree about the 1.2 document")
        from_file=xosc.ParseOpenScenario(path)
        if type(from_file).__name__!="Scenario" or hasattr(from_file,"name"):
            fail("native",f"reading the written file now yields {type(from_file).__name__} carrying {sorted(vars(from_file))}; the reviewed reader returns a Scenario holding no name attribute at all, since the scenario name survives only as the file-header description")
        if (from_file.version_major,from_file.version_minor)!=(1,2):
            fail("native",f"the file reader reports version {from_file.version_major}.{from_file.version_minor} rather than the reviewed 1.2")
        if from_file.parameters.get_element().find("ParameterDeclaration").attrib.get("value")!=str(n):
            fail("native",f"the observation read back through the file reader is {from_file.parameters.get_element().find('ParameterDeclaration').attrib.get('value')!r} rather than {n}")
        stamps=[scene.get_element().find("FileHeader").attrib.get("date") for _ in range(2)]
        if stamps[0]==stamps[1]:
            fail("native",f"the file header date is now stable at {stamps[0]!r}; the reviewed writer regenerates it on every serialisation, which is why no byte-equality claim is made across two renders of the same scenario")
        header_after={k:v for k,v in from_file.get_element().find("FileHeader").attrib.items() if k!="date"}
        if header_after!={"description":"oaif scenario","author":"OAIF","revMajor":"1","revMinor":"2"}:
            fail("native",f"the re-read header now carries {header_after} rather than the reviewed description, author and 1.2 revision pair")
        absent=None
        try:
            absent=f"accepted as {xosc.ParseOpenScenario(os.path.join(work,'nope.xosc'))}"
        except FileNotFoundError as err:
            absent=str(err)
        if not absent.endswith("nope.xosc'") or "No such file" not in absent:
            fail("native",f"a missing scenario file now reports {absent!r} rather than the reviewed operating-system refusal")
        warped=None
        try:
            warped=f"accepted as {xosc.Scenario.parse(ET.fromstring('<Wrong/>'))}"
        except Exception as err:
            warped=f"{type(err).__name__}: {err}"
        if warped!="XMLStructureError: Mandatory field FileHeader not found in Wrong":
            fail("native",f"a foreign root element now reports {warped!r} rather than the reviewed structural refusal naming the missing field")

        # --- version gating and refusals ---
        gate={}
        for minor in (0,1,2,3):
            with warnings.catch_warnings(record=True) as caught:
                warnings.simplefilter("always")
                try:
                    built=build(minor=minor)
                    ET.tostring(built.get_element(),encoding="utf-8")
                    outcome=f"accepted {built.version_major}.{built.version_minor}"
                except Exception as err:
                    outcome=f"{type(err).__name__}: {err}"
                gate[minor]=(outcome,[str(w.message) for w in caught])
        if gate[0][0]!="OpenSCENARIOVersionError: UsedArea is not supported in OpenSCENARIO V1.0, was introduced in OpenSCENARIO V1.1":
            fail("native",f"a 1.0 document now reports {gate[0][0]!r} rather than the reviewed refusal naming the revision that introduced the feature")
        if [gate[m][0] for m in (1,2,3)]!=["accepted 1.1","accepted 1.2","accepted 1.3"]:
            fail("native",f"the three supported revisions now report {[gate[m][0] for m in (1,2,3)]} rather than the reviewed accepted pair for one, two and three")
        noisy=lambda m:"truth value" in m and "in future versions" in m and "'len(elem)'" in m
        if [any(noisy(m) for m in gate[k][1]) for k in (0,1,2,3)]!=[True,True,True,True]:
            fail("native",f"the truth-value deprecation the model raises about its own element handling is now missing from {[(k, gate[k][1]) for k in (0,1,2,3) if not any(noisy(m) for m in gate[k][1])]}; the reviewed render carries it whatever the revision, and the sentence itself is the interpreter's wording and drifts between patch levels (measured 'will raise an exception' on 3.12.3 and 'will always return True' on 3.14), so only the phrase common to both is pinned")
        deprecated="Priority.overwrite is not part of OpenSCENARIO V1.2, was deprecated in V1.1 and replaced with: override"
        if [deprecated in gate[m][1] for m in (0,1,2,3)]!=[False,False,True,False]:
            fail("native",f"the deprecated priority now warns for revisions {[m for m in (0,1,2,3) if deprecated in gate[m][1]]} rather than for revision two alone")
        if [w for w in gate[3][1] if "Priority.overwrite" in w]!=["Priority.overwrite is not part of OpenSCENARIO V1.3, was deprecated in V1.1 and replaced with: override"]:
            fail("native",f"a 1.3 render now reports {[w for w in gate[3][1] if 'Priority.overwrite' in w]} rather than the reviewed deprecation naming the revision it is rendered against")
        beyond=[]
        for minor in (4,5):
            try:
                build(minor=minor);beyond.append(f"{minor} accepted")
            except Exception as err:
                beyond.append(f"{minor} {err}")
        if beyond!=["4 OpenSCENARIO V1.4 is not supported. Max supported version is V1.3.","5 OpenSCENARIO V1.5 is not supported. Max supported version is V1.3."]:
            fail("native",f"the two unlisted revisions now report {beyond} rather than the reviewed ceiling refusal naming each requested revision")
        if (xosc.VersionBase.version_major,xosc.VersionBase.version_minor)!=(1,3):
            fail("native",f"the refused builds now leave the model at {xosc.VersionBase.version_major}.{xosc.VersionBase.version_minor}; the reviewed model keeps the revision of the last document it accepted")
        xosc.VersionBase.setVersion(1,1)
        if (xosc.VersionBase.version_major,xosc.VersionBase.version_minor)!=(1,3):
            fail("native",f"the class level revision setter now reports {xosc.VersionBase.version_major}.{xosc.VersionBase.version_minor}; the reviewed call is a plain instance method, so its first argument is consumed as self and the revision does not move")
        xosc.VersionBase.setVersion(None,1,2)
        if (xosc.VersionBase.version_major,xosc.VersionBase.version_minor)!=(1,2):
            fail("native",f"the revision setter called with an explicit self now reports {xosc.VersionBase.version_major}.{xosc.VersionBase.version_minor} rather than the reviewed 1.2")
        legacy=None
        try:
            legacy=ET.tostring(xosc.Weather(cloudstate=xosc.CloudState.free).get_element(),encoding="unicode")
        except Exception as err:
            legacy=f"{type(err).__name__}: {err}"
        if legacy!="OpenSCENARIOVersionError: Cloudstate is replaced with FractionalCloudCover for OSC versions > 1.1":
            fail("native",f"the retired cloud record now reports {legacy!r} rather than the reviewed replacement named for revisions above 1.1")
        xosc.VersionBase.setVersion(None,1,1)
        kept=None
        newer=None
        try:
            kept=ET.tostring(xosc.Weather(cloudstate=xosc.CloudState.free).get_element(),encoding="unicode")
        except Exception as err:
            kept=f"{type(err).__name__}: {err}"
        try:
            newer=ET.tostring(xosc.Weather(cloudstate=xosc.FractionalCloudCover.zeroOktas).get_element(),encoding="unicode")
        except Exception as err:
            newer=f"{type(err).__name__}: {err}"
        if kept!='<Weather cloudState="free" />':
            fail("native",f"the retired cloud record at 1.1 now renders {kept!r} rather than the reviewed attribute spelling with a capital second letter")
        if newer!="OpenSCENARIOVersionError: FractionalCloudCover.zeroOktas is not part of OpenSCENARIO V1.1, was introduced in V1.2":
            fail("native",f"a later cloud member offered at 1.1 now reports {newer!r} rather than the reviewed refusal naming the revision that introduced it")
        build(minor=2)
        if (xosc.VersionBase.version_major,xosc.VersionBase.version_minor)!=(1,2):
            fail("native",f"the model rests at {xosc.VersionBase.version_major}.{xosc.VersionBase.version_minor} after the reviewed document is rebuilt rather than at the reviewed 1.2")
        wrapped=None
        try:
            xosc.Entities().add_scenario_object("x",xosc.ScenarioObject("y",xosc.Vehicle("v",xosc.VehicleCategory.car,xosc.BoundingBox(1,1,1,0,0,0),xosc.Axle(0,1,1,1,0),xosc.Axle(0,1,1,1,0),10,10,10)))
            wrapped="accepted"
        except TypeError as err:
            wrapped=str(err)
        if not wrapped.startswith("entityobject is not of type CatalogReference, Vehicle"):
            fail("native",f"an entity registration handed an already wrapped object now reports {wrapped!r} rather than the reviewed type refusal")
        single=xosc.RoadNetwork("only.xodr")
        single.add_used_area_position(xosc.WorldPosition(0,0,0))
        narrow=None
        try:
            single.get_element();narrow="accepted"
        except Exception as err:
            narrow=str(err)
        if narrow!='To use "usedArea" more than 1 used_area_position is needed.':
            fail("native",f"a road network with one used-area corner now reports {narrow!r} rather than the reviewed pair requirement")
        if [c.tag for c in xosc.RoadNetwork("only.xodr").get_element()]!=["LogicFile"]:
            fail("native","a road network without a scene graph no longer omits that record")
        loose=None
        try:
            xosc.Parameter("p","nonsense","1");loose="accepted"
        except ValueError as err:
            loose=str(err)
        if loose!="nonsense is not a valid string input for Enumeration type <class 'scenariogeneration.xosc.enumerations.ParameterType'>":
            fail("native",f"an unlisted parameter type now reports {loose!r} rather than the reviewed enumeration refusal naming the class")
        crossed=None
        try:
            xosc.Act("a",xosc.ValueTrigger("t",0,xosc.ConditionEdge.rising,xosc.SimulationTimeCondition(0.0,xosc.Rule.greaterThan)),xosc.ValueTrigger("s",0,xosc.ConditionEdge.falling,xosc.SimulationTimeCondition(1.0,xosc.Rule.greaterThan)))
            crossed="accepted"
        except ValueError as err:
            crossed=str(err)
        if crossed!="the stoptrigger provided is not of type StopTrigger":
            fail("native",f"a start-point trigger used as the act stop now reports {crossed!r} rather than the reviewed refusal")
        forced=None
        try:
            xosc.Init().add_init_action("e",xosc.UserDefinedAction(xosc.CustomCommandAction("x","y")))
            forced="accepted"
        except TypeError as err:
            forced=str(err)
        if forced!="the action provided is a global action, please use add_global_action instead":
            fail("native",f"a global action offered to the init section now reports {forced!r} rather than the reviewed redirection")
        stray=None
        try:
            xosc.Act("a","not a trigger");stray="accepted"
        except TypeError as err:
            stray=str(err)
        if stray!="starttrigger is not a valid TriggerType":
            fail("native",f"a plain string offered as the act start now reports {stray!r} rather than the reviewed type refusal")
        # The document the model wrote and re-read is the artifact: how many octets and elements it holds in
        # memory and on disk, what the reader reports for its version and header, where the observation landed
        # as a coordinate and how wide the bundled schema it validated against is.
        measured("openscenario_u32","the OpenSCENARIO document the pinned model wrote and parsed back",n,
            in_memory_tree_octets=len(encoded),written_file_octets=len(raw),
            re_parsed_tree_octets=len(rear),document_elements=len(list(head.iter())),
            re_parsed_elements=len(list(again.iter())),declared_parameter_value=declaration["value"],
            placed_world_x=position["x"],road_length_attribute=root.find("road").attrib.get("length"),
            dissected_version=f"{roundtrip.version_major}.{roundtrip.version_minor}",
            re_read_header=str(header_after),bundled_schema_octets=str(sizes.get("OpenSCENARIO_1_2.xsd")))
    finally:
        shutil.rmtree(work, ignore_errors=True)

def openscenario_u32(contract,p,value):
    """Author, validate and re-parse one OpenSCENARIO document carrying one observation through the pinned model."""
    return _exchange_slice(contract,p,value,"openscenario_u32")
