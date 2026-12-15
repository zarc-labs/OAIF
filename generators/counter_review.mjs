/** Deterministic metadata for one review-only sample, not a general IDL compiler. */
function generate(model, sourceBlob) {
  const s=model.semantic;
  if(model.status!=="REVIEW_ONLY"||model.normative_admission!==false||
     s.id!=="example.oaif.counter-sample"||s.revision!=="0.1.0"||
     JSON.stringify(s.fields)!==JSON.stringify([
       {id:"sequence",type:"u64",presence:"required"},
       {id:"status",type:"enum",members:["available","unavailable"],presence:"required"},
       {id:"value",type:"i64",presence:"required iff status available; forbidden otherwise"}])||
     JSON.stringify(s.integer_bounds)!==JSON.stringify({u64:["0","18446744073709551615"],i64:["-9223372036854775808","9223372036854775807"]})||
     model.representations.map(x=>x.id).join(",")!=="example.canonical-decimal-json,example.fixed-big-endian"||
     model.representations[1].encoding!=="One tag byte (00 unavailable, 01 available), then unsigned 64-bit sequence in network byte order, then signed two's-complement 64-bit value in big-endian order iff available; exact lengths 9 or 17 bytes. Fixture hex is a test adapter, not the encoding."||
     typeof sourceBlob!=="string"||sourceBlob.length!==40||/[^a-f0-9]/.test(sourceBlob))throw Error("unsupported review model");
  const metadata={semantic_id:s.id,semantic_revision:s.revision,source_blob:sourceBlob,
    generator_revision:"counter-metadata/1",binary_representation:model.representations[1].id,
    absent_tag:0,present_tag:1,absent_size:9,present_size:17};
  const json=JSON.stringify(metadata,null,2);
  const header=[
    "/* Generated review metadata; not an approved ABI. */",
    "#ifndef OAIF_REVIEW_COUNTER_METADATA_H","#define OAIF_REVIEW_COUNTER_METADATA_H",
    '#define OAIF_COUNTER_REVIEW_ID "'+metadata.semantic_id+'"',
    '#define OAIF_COUNTER_REVIEW_REVISION "'+metadata.semantic_revision+'"',
    '#define OAIF_COUNTER_REVIEW_SOURCE_BLOB "'+sourceBlob+'"',
    '#define OAIF_COUNTER_REVIEW_GENERATOR "'+metadata.generator_revision+'"',
    '#define OAIF_COUNTER_REVIEW_BINARY_ID "'+metadata.binary_representation+'"',
    "#define OAIF_COUNTER_REVIEW_ABSENT_TAG 0u","#define OAIF_COUNTER_REVIEW_PRESENT_TAG 1u",
    "#define OAIF_COUNTER_REVIEW_ABSENT_SIZE 9u","#define OAIF_COUNTER_REVIEW_PRESENT_SIZE 17u","#endif",""
  ].join("\n");
  return {"include/oaif/counter_metadata.h":header,
    "metadata.json":json+"\n",
    "metadata.py":"# Generated review metadata.\nMETADATA = "+json+"\n",
    "metadata.mjs":"// Generated review metadata.\nexport const METADATA = "+json+";\n"};
}
export { generate };
