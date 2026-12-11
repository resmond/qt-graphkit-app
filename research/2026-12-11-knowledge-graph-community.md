# TrustGraph and the knowledge-graph community (2026-12-11)

A conversation with the owner: what TrustGraph and its companions and competitors (knowledge
graphs, context graphs, ontologies, GraphRAG) do that we have not considered, plus a scan of
small targeted models on Hugging Face used in graph-building pipelines. Scouting only; see
[README](README.md). The elevation is at the end.

## TrustGraph

Apache 2.0; "the open source ontology hypergraph toolkit for AI agents" (taglines vary; some docs
contradict each other). Microservices over Apache Pulsar; graphs in Cassandra, Neo4j, Memgraph or
FalkorDB; vectors in Qdrant or Milvus; Docker or Kubernetes; a web Workbench. Version 2 in March
2026.

What it does differently:
1. **The ontology gates extraction.** OWL ontologies; a similarity search picks the part of the
   ontology relevant to each chunk and sends only that to the model; extracted triples that
   break domain, range or subclass rules are **rejected**. "Not a full OWL reasoner."
2. **Provenance in PROV-O** from document to page to chunk to edge; retrieval and agent traces
   stored in the same graph (named graphs) and queryable; command-line "explain" tools.
3. **Context cores**: portable knowledge bundles (edges, schema, embeddings, metadata) as
   `.core` files; offline / online / loaded; shareable, versionable.
4. **Query-time policy filtering**: SHACL-AF rules in the graph; each node a query touches is
   allowed, filtered (silently) or a violation (removed and logged); for SPARQL, GraphRAG and
   agent queries alike.
5. **The platform's own state in the graph** (prompts, flows, configs, policies, audit), named
   graphs as versions. (Our backstage graph shows the app's state as a graph: same instinct.)
6. **Small specialised models beside the LLM**: a DistilBERT classifier trained automatically
   from labelled examples, with confidence; "decision scoring" in ONNX (~35 ms); cross-encoder
   rerankers.
7. **Agents**: ReAct, plan-then-execute, supervisor; MCP server and client; tools registered at
   runtime.

Little temporal reasoning (validity dates on policy assignments only).

## The wider community

- **Context graphs** (the 2026 trend; Thoughtworks Radar "Assess", April 2026): decision traces
  (trigger, context considered, proposal, resolution, outcome); policies, exceptions and
  precedents as linked nodes. "A knowledge graph stores facts; a context graph stores
  decisions" (Arize); "reasoning memory" (Neo4j).
- **Graphiti** (Zep): agent memory with two times per fact (temporal note).
- **Microsoft GraphRAG**: community detection plus layered community summaries, for questions
  about a whole corpus.
- **LightRAG** (fast, cheap document Q&A), **Cognee** (self-improving memory), **Neo4j GraphRAG**
  (the mature choice on Neo4j).
- **OntoGPT / SPIRES** (Monarch Initiative): extraction from text **into a LinkML schema**, our
  schema language; recursive prompting per slot; grounding to ontology identifiers; any model
  via LiteLLM.

## Small targeted models (Hugging Face), by category

| Category | Examples | Use for us |
|---|---|---|
| Zero-shot entity / relation / classification encoders | GLiNER, GLiNER2, GLiREL, GLiNER-Relex | tag forum posts, issues, docs with our terms cheaply |
| Schema-guided extraction | NuExtract 2.0 (2B, 8B MIT; 4B Qwen research licence; NuExtract3 announced; GGUF); OntoGPT/SPIRES | fill a LinkML-shaped template from text, locally |
| Triple extraction | Triplex, Phi-3 Mini Graph | weakest fit: our facts come from parsers |
| Text to Cypher | neo4j/text2cypher-2024v1 (~44k examples); Neo4j's Gemma-2-9B fine-tune; a 135M SmolLM2 fine-tune (too small for schemas, its author says) | a local translator, and a benchmark for the Retrieval verdict |
| Code embeddings | CodeRankEmbed (137M), jina-code-embeddings 0.5B / 1.5B, Qwen3-Embedding | the vector half of roadmap item 9 |
| Rerankers | jina-reranker-v3 (0.6B, listwise), cross-encoders | second stage after Cypher or vectors |
| Fine-tunable classifiers (from memory) | ModernBERT, CodeBERT, UniXcoder | distil LLM labels into a classifier |
| Other (from memory, unchecked) | coreference (fastcoref, Maverick), entity linking (ReLiK, ReFinED), PyKEEN link prediction | linking text to nodes; suggesting missing edges |

## Gaps and opportunities (ranked)

Our facts come from parsers, not LLM extraction (a strength), so triple extractors matter least.

- **X1. A context graph of our own decisions** (topic f). Decision traces already exist, scattered:
  ADRs, D-numbered decisions, briefs, dossiers, research notes with lift / adapt / drop, the
  trail with `gk.driver`, the planned journal. Decisions as nodes linked to the code, terms and
  milestones they affect. The owner: this would be awesome provenance for a dossier for a new
  feature or cluster of features, showing what was considered, accepted and rejected, and why.
- **X2. Check LLM tags against the schema** (topic e): LinkML can generate SHACL; validate tags
  and edges before they enter the graph (TrustGraph's rejection rule, our way).
- **X3. Only the relevant schema slice per question** (topics a, d): the D35 schema graph picks
  the slice for a local model (text-to-Cypher, tagging); TrustGraph's OntologyRAG.
- **X4. Distil expensive labels into a small model** (topic b): the pilot's and the static rules'
  labels train a ModernBERT / CodeBERT-class classifier that labels every function; low
  confidence goes to an LLM. The scored gold set is the test set.
- **X5. Local text-to-Cypher with the Neo4j dataset** (topic a): scored on our question set; feeds
  the Retrieval verdict.
- **X6. Code embeddings and a reranker** (topic a): the concrete picks for roadmap item 9.
- **X7. Community summaries** (topic e): a summary per cluster of the Structure layer.
- **X8. Portable graph slices** (outreach): a loadable slice for one module or work item with its
  provenance, so others can try the graph without our pipeline.
- **X9. Provenance in PROV-O terms**: finish mapping `evidence`, `trust`, `derived_by` (the
  LinkML schema already has `prov:used`) before publishing schemas.
- **X10. Policy filtering**: once private materials and public slices share a graph, or MCP
  serves others.

Skipped: full RDF / SPARQL stacks, hypergraph / RDF-star storage, a Pulsar-style platform.

## Elevation (2026-12-11)

Decided with the owner ("go with that"; X1 particularly):
- **Elevated: X1** decision graph: cadcam-kg `program/briefs/2026-12-11-decision-graph.md`.
- **Elevated: X4** distilled classifier: codegraph `docs/briefs/2026-12-11-distilled-classifier.md`.
- **Planned as research tasks** in cadcam-kg `program/research/2026-12-01-graphrag-llm-skills.md`:
  R37 (X1, topic f), R38 (X2, topic e), R39 (X3, topics a / d), R40 (X4, topic b), R41 (X5, topic a),
  R42 (X6, topic a).
- **Future considerations** (cadcam-kg roadmap item 25): X7, X8, X9, X10.

## Sources

- TrustGraph: [GitHub](https://github.com/trustgraph-ai/trustgraph), [release 2](https://trustgraph.ai/news/release-2-1/),
  [docs](https://docs.trustgraph.ai/), [architecture](https://docs.trustgraph.ai/architecture/architecture.html),
  [context cores](https://docs.trustgraph.ai/guides/context-cores/), [policy filtering](https://docs.trustgraph.ai/guides/policy-filtering/),
  [Atlan overview](https://atlan.com/know/ai-agent/knowledge-graph/what-is-trustgraph-used-for-in-ai-pipelines/),
  [Knowledge Cards paper](https://arxiv.org/pdf/2608.26176)
- Context graphs: [Thoughtworks Radar](https://www.thoughtworks.com/en-br/radar/techniques/context-graph),
  [Arize glossary](https://arize.com/glossary/context-graph/), [Arize blog](https://arize.com/blog/how-context-graphs-turn-agent-traces-into-durable-business-assets.md),
  [Neo4j decision traces](https://neo4j.com/blog/agentic-ai/context-graph-decision-traces/)
- Landscape: [Atlan tools compared](https://atlan.com/know/context-graph/context-graph-tools-compared/),
  [GraphRAG frameworks 2026](https://andrew.ooo/answers/best-graphrag-frameworks-2026/),
  [GraphRAG buyer's guide](https://medium.com/@tongbing00/graphrag-in-2026-a-practical-buyers-guide-to-knowledge-graph-augmented-rag-43e5e72d522d),
  [AI-native graph DB landscape](https://dev.to/yigit-konur/the-ai-native-graphdb-graphrag-graph-memory-landscape-market-catalog-2198)
- OntoGPT/SPIRES: [paper](https://arxiv.org/html/2304.02711v2), [PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC10924283)
- Models: [GLiREL](https://arxiv.org/html/2501.03172), [GLiNER multi-task](https://arxiv.org/html/2406.12925v2),
  [GLiNER2](https://towardsdatascience.com/gliner2-extracting-structured-information-from-text/),
  [GLiNER-Relex](https://www.alphaxiv.org/abs/2605.10108v1),
  [Triplex / Phi-3](https://preview.aclanthology.org/acl25-workshop-ingestion/2025.bionlp-1.9.pdf),
  [NuExtract 2.0](https://huggingface.co/collections/numind/nuextract-20),
  [Text2Cypher paper](https://arxiv.org/html/2412.10064v1), [Neo4j Text2Cypher model](https://neo4j.com/blog/developer/fine-tuned-text2cypher-2024-model/),
  [SmolLM2 text2cypher](https://huggingface.co/Harshini1008/smollm2-135m-text2cypher),
  [CodeRankEmbed](https://huggingface.co/nomic-ai/CodeRankEmbed),
  [jina-code-embeddings](https://jina.ai/news/jina-code-embeddings-sota-code-retrieval-at-0-5b-and-1-5b),
  [code search benchmark](https://arxiv.org/pdf/2605.04615)
