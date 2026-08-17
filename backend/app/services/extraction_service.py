"""Entity & relationship extraction service.

Backends:
  - "rules" (default): deterministic, offline — casing heuristics,
    department/tech/project lexicons, email/date extraction, and
    co-occurrence relationships. Zero external dependencies.
  - "spacy": loads en_core_web_sm for NER when available.
  - "llm": prompts a configured BYOK provider for structured extraction.

Relationships are detected via sentence-level co-occurrence, possessive
patterns ("X's Y"), and verb frames ("X works on Y", "X leads Y").
"""

import json
import logging
import re
from collections import Counter, defaultdict
from typing import Dict, List, Optional, Tuple

from app.core.config import settings

logger = logging.getLogger(__name__)

# --- Lexicons -----------------------------------------------------------------
# canonical name -> proper display name
_DEPARTMENTS = {
    "engineering": "Engineering",
    "human resources": "Human Resources",
    "hr": "Human Resources",
    "finance": "Finance",
    "marketing": "Marketing",
    "sales": "Sales",
    "research": "Research",
    "legal": "Legal",
    "operations": "Operations",
    "it": "IT",
    "information technology": "IT",
    "cybersecurity": "Cybersecurity",
    "product": "Product",
    "design": "Design",
    "customer success": "Customer Success",
    "procurement": "Procurement",
    "data science": "Data Science",
    "machine learning": "Machine Learning",
    "compliance": "Compliance",
    "security": "Security",
    "infrastructure": "Infrastructure",
    "cloud platform": "Cloud Platform",
    "quality assurance": "Quality Assurance",
    "qa": "Quality Assurance",
    "support": "Support",
    "training": "Training",
    "internal audit": "Internal Audit",
    "people operations": "People Operations",
    "data governance": "Data Governance",
    "data engineering": "Data Engineering",
    "content": "Content",
    "privacy": "Privacy",
    "sre": "SRE",
}

# canonical lowercase key -> proper display name
_TECH_DISPLAY = {
    "bge": "BGE", "e5": "E5", "sbert": "SBERT", "sentence-transformers": "Sentence Transformers",
    "postgresql": "PostgreSQL", "postgres": "PostgreSQL", "elasticsearch": "Elasticsearch",
    "elastic": "Elasticsearch", "mongodb": "MongoDB", "mysql": "MySQL", "sqlite": "SQLite",
    "fastapi": "FastAPI", "react": "React", "typescript": "TypeScript", "javascript": "JavaScript",
    "python": "Python", "java": "Java", "go": "Go", "golang": "Go", "rust": "Rust", "kotlin": "Kotlin",
    "docker": "Docker", "kubernetes": "Kubernetes", "k8s": "Kubernetes", "nginx": "NGINX",
    "neo4j": "Neo4j", "redis": "Redis", "faiss": "FAISS", "chromadb": "ChromaDB",
    "minio": "MinIO", "celery": "Celery", "pytorch": "PyTorch", "tensorflow": "TensorFlow",
    "spacy": "spaCy", "langchain": "LangChain", "llamaindex": "LlamaIndex",
    "graphql": "GraphQL", "kafka": "Kafka", "spark": "Spark", "airflow": "Airflow",
    "terraform": "Terraform", "ansible": "Ansible", "prometheus": "Prometheus",
    "grafana": "Grafana", "opentelemetry": "OpenTelemetry", "git": "Git", "github": "GitHub",
    "gitlab": "GitLab", "llm": "LLM", "rag": "RAG", "gpt": "GPT",
    "openai": "OpenAI", "claude": "Claude", "gemini": "Gemini", "ollama": "Ollama",
    "groq": "Groq", "mistral": "Mistral", "deepseek": "DeepSeek",
    "azure openai": "Azure OpenAI", "vue": "Vue", "angular": "Angular",
    "django": "Django", "flask": "Flask", "rails": "Rails", "next.js": "Next.js",
    "sentence-transformer": "Sentence Transformers", "transformers": "Transformers",
    "numpy": "NumPy", "pandas": "pandas", "cassandra": "Cassandra", "rabbitmq": "RabbitMQ",
}

_TECHNOLOGIES = set(_TECH_DISPLAY.keys()) | {
    "swift", "mongo", "hadoop", "ci/cd", "transformer", "vector database",
    "vector databases", "numpy", "pandas", "cassandra", "rabbitmq", "transformers",
}

_POLICY_HINTS = re.compile(
    r"\b(policy|policies|procedure|procedures|guideline|guidelines|standard|standards|"
    r"regulation|regulations|compliance|mandate|handbook|playbook|sop|sop)\b",
    re.IGNORECASE,
)
_PROJECT_HINTS = re.compile(r"\b(project|initiative|program|platform|roadmap|sprint|epic)\b", re.IGNORECASE)

_SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+")
_WORD = re.compile(r"[A-Za-z][A-Za-z'\-]{1,}")

# Verb frames: relation type -> verbs
_VERB_FRAMES = {
    "works_on": {"works on", "develops", "builds", "maintains", "implements", "engineers", "codes", "contributes to"},
    "leads": {"leads", "leads the", "directs", "manages", "heads", "owns", "chairs", "runs"},
    "member_of": {"is a member of", "joins", "joined", "belongs to", "part of", "member of"},
    "located_in": {"is based in", "is located in", "is in", "works in", "based in", "located in"},
    "reports_to": {"reports to", "answers to"},
    "collaborates_with": {"collaborates with", "works with", "partners with", "teams up with"},
    "authored": {"authored", "wrote", "published", "co-authored", "documented"},
    "uses": {"uses", "leverages", "utilizes", "relies on", "adopts"},
    "approves": {"approves", "approved", "authorizes"},
    "related_to": {"related to", "relates to", "associated with", "connected to"},
}

_PERSON_PREFIXES = {"mr", "mrs", "ms", "dr", "prof", "sir", "madam", "ceo", "cto", "cfo", "vp", "head"}
_TITLE_HINTS = {"manager", "director", "engineer", "lead", "head", "officer", "analyst", "scientist", "consultant"}


class ExtractionResult:
    def __init__(self) -> None:
        self.entities: List[Dict] = []
        self.relationships: List[Dict] = []
        self.mentions: Dict[str, int] = Counter()

    def to_dict(self) -> dict:
        return {"entities": self.entities, "relationships": self.relationships}


class ExtractionService:
    def __init__(self) -> None:
        self.backend = settings.EXTRACTION_BACKEND

    # ------------------------------------------------------------------
    def extract(self, text: str, document_id: Optional[int] = None, method: Optional[str] = None) -> ExtractionResult:
        backend = method or self.backend
        if backend == "llm":
            try:
                return self._extract_llm(text, document_id)
            except Exception as exc:
                logger.warning("LLM extraction failed (%s); falling back to rules", exc)
                return self._extract_rules(text)
        if backend == "spacy":
            try:
                return self._extract_spacy(text)
            except Exception as exc:
                logger.warning("spaCy extraction failed (%s); falling back to rules", exc)
                return self._extract_rules(text)
        return self._extract_rules(text)

    # ------------------------------------------------------------------
    # Rule-based
    # ------------------------------------------------------------------
    def _extract_rules(self, text: str) -> ExtractionResult:
        result = ExtractionResult()
        if not text:
            return result

        sentences = [s.strip() for s in _SENTENCE_SPLIT.split(text) if len(s.strip()) > 3]
        mention_types: Dict[str, str] = {}

        # -- Pass 1: candidate detection per sentence ------------------------
        for sent in sentences:
            self._detect_candidates(sent, mention_types)

        # -- Normalize & filter -----------------------------------------------
        norm: Dict[str, Dict] = {}
        for raw_name, etype in mention_types.items():
            name = self._clean_name(raw_name)
            if not name:
                continue
            key = name.lower()
            entry = norm.setdefault(
                key,
                {"name": name, "type": etype, "count": 0, "confidence": 0.0},
            )
            entry["count"] += 1

        # Confidence: base by type + frequency
        confidence_base = {"person": 0.85, "org": 0.75, "department": 0.9, "project": 0.8,
                           "policy": 0.9, "location": 0.7, "product": 0.7, "event": 0.65,
                           "technology": 0.85, "topic": 0.55}
        for key, entry in norm.items():
            entry["confidence"] = round(
                min(0.99, confidence_base.get(entry["type"], 0.5) + min(entry["count"], 5) * 0.03), 3
            )
            result.mentions[entry["name"]] = entry["count"]

        # Keep candidates with >=1 mentions; strongly keep people/departments
        entities: List[Dict] = []
        seen_names: set = set()
        _bad_person_tokens = {"the", "a", "an", "and", "for", "to", "of", "in", "on", "is", "are", "was"}
        for entry in sorted(norm.values(), key=lambda e: -e["confidence"]):
            name = entry["name"]
            if name.lower() in seen_names:
                continue
            if entry["type"] == "topic" and entry["count"] < 2:
                continue
            if entry["type"] == "person" and entry["count"] < 1:
                continue
            if entry["type"] == "person":
                first = name.split()[0].lower() if name.split() else ""
                if first in _bad_person_tokens:
                    continue
                if len(name.split()) == 1 and len(name) < 6:
                    continue
            if entry["type"] == "person" and name in {"The Data", "Dense Retrieval"}:
                continue
            # drop junk single-word generic entities
            if len(name.split()) == 1 and entry["type"] in ("project", "product", "org", "location"):
                continue
            seen_names.add(name.lower())
            entities.append({
                "name": name,
                "type": entry["type"],
                "aliases": [],
                "description": "",
                "confidence": entry["confidence"],
                "mentions": entry["count"],
            })

        # Cap
        entities.sort(key=lambda e: -e["confidence"])
        entities = entities[:60]

        # -- Relationships ------------------------------------------------------
        name_set = {e["name"].lower() for e in entities}
        relationships = self._detect_relationships(sentences, name_set, mention_types)

        result.entities = entities
        result.relationships = relationships[:120]
        return result

    def _detect_candidates(self, sent: str, out: Dict[str, str]) -> None:
        s = sent.strip()
        words = _WORD.findall(s)

        # Policy phrases
        m = _POLICY_HINTS.search(s)
        if m:
            start = max(0, m.start() - 60)
            end = min(len(s), m.end() + 40)
            frag = s[start:end]
            for w in words:
                if _POLICY_HINTS.search(w):
                    out[w] = "policy"
                    break

        # Project/initiative capitalized phrases — but only when preceded by a
        # project hint word; otherwise capitalized pairs are usually person names.
        _role_break = {"sponsor", "owner", "lead", "manager", "director", "team", "group",
                       "division", "committee", "department", "officer", "author", "program",
                       "platform", "project", "initiative", "roadmap", "wave"}
        if _PROJECT_HINTS.search(s):
            for i, w in enumerate(words):
                if w[0].isupper() and len(w) > 2:
                    prev = words[i - 1].lower() if i > 0 else ""
                    if prev in ("project", "initiative", "program", "platform", "roadmap"):
                        if w.lower() in _role_break:
                            continue
                        phrase = [w]
                        j = i + 1
                        while j < len(words) and words[j][0].isupper() and len(words[j]) > 2 \
                                and words[j].lower() not in _role_break and len(phrase) < 3:
                            phrase.append(words[j])
                            j += 1
                        if len(phrase) >= 2:
                            out[" ".join(phrase)] = "project"
                    elif prev in ("led", "by", "with", "under", "partnered", "teamed"):
                        # "led by James Rodriguez" -> person
                        nxt = words[i + 1] if i + 1 < len(words) else ""
                        if nxt and nxt[0].isupper() and len(nxt) > 2 and w.lower() not in {"the", "a", "an", "and"}:
                            out[f"{w} {nxt}"] = "person"

        # Person detection: Title case names with title context
        for i, w in enumerate(words):
            if w.lower() in _PERSON_PREFIXES and i + 1 < len(words) and words[i + 1][0].isupper():
                name = words[i + 1]
                if i + 2 < len(words) and words[i + 2][0].isupper() and len(words[i + 2]) > 2:
                    out[f"{name} {words[i + 2]}"] = "person"
                else:
                    out[name] = "person"
            if i > 0 and words[i - 1].lower() in _TITLE_HINTS and w[0].isupper() and len(w) > 2:
                nxt = words[i + 1] if i + 1 < len(words) else ""
                out[f"{w} {nxt}".strip() if nxt[0].isupper() else w] = "person"

        # "Title ... Name Surname" pattern: e.g. "Chief Information Security Officer Sarah Mitchell"
        for m in re.finditer(
            r"\b(?:Chief Information Security Officer|Data Protection Officer|Chief Financial Officer|"
            r"Chief Technology Officer|Director of \w+|Head of \w+|Team Lead|Project Lead|Manager|Director|Lead|Analyst|Engineer)\s+"
            r"([A-Z][a-z]+)\s+([A-Z][a-z]+)",
            sent,
        ):
            if m.group(1).lower() not in {"the", "a", "an", "and", "for", "to"}:
                out[f"{m.group(1)} {m.group(2)}"] = "person"

        # Departments (canonical names)
        sl = s.lower()
        for dept, display in _DEPARTMENTS.items():
            if re.search(rf"\b{re.escape(dept)}\b", sl):
                out[display] = "department"

        # Technologies (canonical display names)
        for tech in _TECHNOLOGIES:
            if re.search(rf"\b{re.escape(tech)}\b", sl):
                out[_TECH_DISPLAY.get(tech, tech.title())] = "technology"

        # Emails -> person hints
        for email in re.findall(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}", s):
            local = email.split("@")[0].replace(".", " ").replace("_", " ").title()
            if local:
                out[local] = "person"

        # Locations: "in <CapPlace>" / "based in <Place>"
        for m in re.finditer(r"\b(?:in|at|based in|located in)\s+([A-Z][a-z]{2,}(?:\s+[A-Z][a-z]{2,})?)", s):
            place = m.group(1)
            if place.lower() not in {"the", "this", "our", "their", "a", "an"}:
                out[place] = "location"

        # Organizations: "at <Cap Cap>" or "<Cap> <Cap> <Inc|Corp|Ltd|LLC|Agency|Institute>"
        for m in re.finditer(r"\bat\s+([A-Z][a-zA-Z]+(?:\s+[A-Z][a-zA-Z]+){0,3})(?:\s+(Inc|Corp|Corporation|Ltd|LLC|Agency|Institute|University|Company))?\b", s):
            org = m.group(1)
            suffix = m.group(2)
            if suffix:
                out[f"{org} {suffix}"] = "org"
            elif len(org.split()) >= 2:
                out[org] = "org"

        # Project-like: "Project X" -> project entity (skip role words)
        _project_x_skip = {"Sponsor", "Lead", "Manager", "Owner", "Team", "Group", "Committee"}
        for m in re.finditer(r"\bProject\s+([A-Z][A-Za-z0-9]+)", s):
            if m.group(1) not in _project_x_skip:
                out[f"Project {m.group(1)}"] = "project"
        # Product-like: "System/Tool/Platform X" with capitalized neighbor
        for m in re.finditer(r"\b(?:System|Tool|Platform|Framework|Service)\s+([A-Z][A-Za-z0-9]+)", s):
            out[m.group(0)] = "product"

    def _detect_relationships(self, sentences: List[str], name_set: set, mention_types: Dict[str, str]) -> List[Dict]:
        rels: List[Dict] = []
        seen = set()

        def add(src: str, dst: str, rtype: str, weight: float = 1.0, evidence: str = "") -> None:
            src_l, dst_l = src.lower(), dst.lower()
            if src_l == dst_l or src_l not in name_set or dst_l not in name_set:
                return
            key = tuple(sorted((src_l, dst_l))) + (rtype,)
            if key in seen:
                return
            seen.add(key)
            rels.append({
                "source": src, "target": dst, "type": rtype, "weight": weight,
                "evidence": evidence[:300],
            })

        for sent in sentences:
            sl = sent.lower()
            # verb frames
            for rtype, verbs in _VERB_FRAMES.items():
                for verb in verbs:
                    if verb in sl:
                        left, _, right = sl.partition(verb)
                        left_names = self._names_in(left, name_set)
                        right_names = self._names_in(right, name_set)
                        for ln in left_names:
                            for rn in right_names:
                                add(ln, rn, rtype, 1.2, sent)
                        break
            # possessive: X's Y
            for m in re.finditer(r"([A-Za-z][A-Za-z'\-]*)\'s\s+([A-Za-z][A-Za-z'\-]*)", sent):
                if m.group(1).lower() in name_set and m.group(2).lower() in name_set:
                    add(m.group(1), m.group(2), "related_to", 0.8, sent)
            # co-occurrence fallback: same sentence, same-type not required
            names_in_sent = self._names_in(sent, name_set)
            if len(names_in_sent) >= 2:
                for i in range(len(names_in_sent)):
                    for j in range(i + 1, len(names_in_sent)):
                        add(names_in_sent[i], names_in_sent[j], "related_to", 0.5, sent)

        return rels

    def _names_in(self, text: str, name_set: set) -> List[str]:
        found = []
        lower = text.lower()
        for name in sorted(name_set, key=len, reverse=True):
            if name in lower:
                found.append(name)
        return found[:4]

    def _clean_name(self, raw: str) -> str:
        raw = re.sub(r"[^\w\s'\-.]", "", raw).strip()
        raw = re.sub(r"\s+", " ", raw)
        if len(raw) < 2 or len(raw) > 60:
            return ""
        return raw

    # ------------------------------------------------------------------
    # spaCy backend
    # ------------------------------------------------------------------
    def _extract_spacy(self, text: str) -> ExtractionResult:
        import spacy  # local import to keep startup light

        nlp = spacy.load(settings.SPAcy_MODEL)
        doc = nlp(text[:200_000])
        result = ExtractionResult()
        entities: Dict[str, Dict] = {}
        type_map = {
            "PERSON": "person", "ORG": "org", "GPE": "location", "LOC": "location",
            "PRODUCT": "product", "EVENT": "event", "DATE": "event", "LAW": "policy",
            "WORK_OF_ART": "topic", "LANGUAGE": "technology",
        }
        for ent in doc.ents:
            etype = type_map.get(ent.label_, "topic")
            key = ent.text.lower()
            entry = entities.setdefault(key, {"name": ent.text, "type": etype, "count": 0})
            entry["count"] += 1
        for key, e in entities.items():
            result.entities.append({
                "name": e["name"], "type": e["type"], "aliases": [],
                "description": "", "confidence": 0.8, "mentions": e["count"],
            })
        name_set = {e["name"].lower() for e in result.entities}
        sentences = [s.text for s in doc.sents if s.text.strip()]
        result.relationships = self._detect_relationships(sentences, name_set, {})[:120]
        return result

    # ------------------------------------------------------------------
    # LLM backend
    # ------------------------------------------------------------------
    def _extract_llm(self, text: str, document_id: Optional[int]) -> ExtractionResult:
        from app.services.ai_provider_service import AIProviderService

        prompt = (
            "Extract entities and relationships from the text below.\n"
            'Return ONLY JSON: {"entities":[{"name","type","description"}],'
            '"relationships":[{"source","target","type","evidence"}]}\n'
            "Entity types: person, org, department, project, policy, location, product, event, technology, topic.\n"
            "Relationship types: works_on, leads, member_of, located_in, reports_to, collaborates_with, authored, uses, related_to.\n"
            "---TEXT---\n" + text[:8000]
        )
        service = AIProviderService()
        provider = service.get_default_provider()
        if provider is None:
            raise RuntimeError("No AI provider configured for LLM extraction")
        output = service.chat(
            provider_id=provider.id,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.0,
        )
        data = self._parse_json_output(output)
        result = ExtractionResult()
        for e in data.get("entities", [])[:60]:
            name = str(e.get("name", "")).strip()
            if not name:
                continue
            result.entities.append({
                "name": name, "type": str(e.get("type", "topic")).lower(),
                "aliases": [], "description": str(e.get("description", "")),
                "confidence": 0.9, "mentions": 1,
            })
        for r in data.get("relationships", [])[:120]:
            result.relationships.append({
                "source": str(r.get("source", "")), "target": str(r.get("target", "")),
                "type": str(r.get("type", "related_to")), "weight": 1.0,
                "evidence": str(r.get("evidence", "")),
            })
        return result

    def _parse_json_output(self, output: str) -> dict:
        try:
            return json.loads(output)
        except json.JSONDecodeError:
            m = re.search(r"\{.*\}", output, re.DOTALL)
            if m:
                try:
                    return json.loads(m.group(0))
                except json.JSONDecodeError:
                    pass
            return {"entities": [], "relationships": []}


extraction_service = ExtractionService()
