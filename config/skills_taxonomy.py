# config/skills_taxonomy.py

from dataclasses import dataclass
from typing import List

@dataclass
class SkillDefinition:
    name: str
    category: str
    aliases: List[str]
    industries: List[str]  # used as hints; not enforced
    prerequisites: List[str]

# Target industries we care about:
# technology, cloud, AI, data, software engineering, finance, healthcare, law

SKILLS_TAXONOMY: list[SkillDefinition] = [
    # --- Core AI/Data ---
    SkillDefinition(
        name="Python",
        category="Data/AI",
        aliases=["python"],
        industries=["technology", "ai", "data", "software"],
        prerequisites=[],
    ),
    SkillDefinition(
        name="SQL",
        category="Data/AI",
        aliases=["sql", "postgresql", "mysql", "sql server"],
        industries=["data", "finance", "healthcare"],
        prerequisites=[],
    ),
    SkillDefinition(
        name="Pandas",
        category="Data/AI",
        aliases=["pandas"],
        industries=["data", "ai"],
        prerequisites=["Python"],
    ),
    SkillDefinition(
        name="NumPy",
        category="Data/AI",
        aliases=["numpy"],
        industries=["data", "ai"],
        prerequisites=["Python"],
    ),
    SkillDefinition(
        name="Scikit-learn",
        category="Data/AI",
        aliases=["scikit-learn", "sklearn"],
        industries=["data", "ai"],
        prerequisites=["Python", "NumPy", "Pandas"],
    ),
    SkillDefinition(
        name="TensorFlow",
        category="Data/AI",
        aliases=["tensorflow"],
        industries=["ai"],
        prerequisites=["Python", "NumPy"],
    ),
    SkillDefinition(
        name="PyTorch",
        category="Data/AI",
        aliases=["pytorch"],
        industries=["ai"],
        prerequisites=["Python", "NumPy"],
    ),
    SkillDefinition(
        name="LLMs",
        category="GenAI",
        aliases=[
            "llm", "large language model", "large-language model",
            "gpt-3", "gpt-3.5", "gpt-4", "gpt-4o", "chatgpt"
        ],
        industries=["ai", "technology", "law", "healthcare", "finance"],
        prerequisites=["Python"],
    ),
    SkillDefinition(
        name="Prompt Engineering",
        category="GenAI",
        aliases=["prompt engineering", "prompt-engineering"],
        industries=["ai", "technology"],
        prerequisites=["LLMs"],
    ),
    SkillDefinition(
        name="RAG",
        category="GenAI",
        aliases=["rag pipeline", "retrieval-augmented generation", "rag"],
        industries=["ai", "technology"],
        prerequisites=["LLMs"],
    ),

    # --- Cloud / DevOps ---
    SkillDefinition(
        name="AWS",
        category="Cloud",
        aliases=["aws", "amazon web services"],
        industries=["cloud", "technology"],
        prerequisites=[],
    ),
    SkillDefinition(
        name="Azure",
        category="Cloud",
        aliases=["azure", "microsoft azure"],
        industries=["cloud", "technology"],
        prerequisites=[],
    ),
    SkillDefinition(
        name="GCP",
        category="Cloud",
        aliases=["gcp", "google cloud platform", "google cloud"],
        industries=["cloud", "technology"],
        prerequisites=[],
    ),
    SkillDefinition(
        name="Docker",
        category="Cloud/DevOps",
        aliases=["docker"],
        industries=["cloud", "software"],
        prerequisites=[],
    ),
    SkillDefinition(
        name="Kubernetes",
        category="Cloud/DevOps",
        aliases=["kubernetes", "k8s"],
        industries=["cloud", "software"],
        prerequisites=["Docker"],
    ),

    # --- Software Engineering ---
    SkillDefinition(
        name="Java",
        category="Software",
        aliases=["java"],
        industries=["software", "finance"],
        prerequisites=[],
    ),
    SkillDefinition(
        name="JavaScript",
        category="Software",
        aliases=["javascript", "js"],
        industries=["software"],
        prerequisites=[],
    ),
    SkillDefinition(
        name="TypeScript",
        category="Software",
        aliases=["typescript", "ts"],
        industries=["software"],
        prerequisites=["JavaScript"],
    ),
    SkillDefinition(
        name="React",
        category="Frontend",
        aliases=["react", "react.js", "reactjs"],
        industries=["software", "technology"],
        prerequisites=["JavaScript"],
    ),
    SkillDefinition(
        name="Node.js",
        category="Backend",
        aliases=["node.js", "nodejs", "node js"],
        industries=["software"],
        prerequisites=["JavaScript"],
    ),
    SkillDefinition(
        name="FastAPI",
        category="Backend",
        aliases=["fastapi"],
        industries=["software"],
        prerequisites=["Python"],
    ),
    SkillDefinition(
        name="Django",
        category="Backend",
        aliases=["django"],
        industries=["software"],
        prerequisites=["Python"],
    ),

    # --- Analytics / BI ---
    SkillDefinition(
        name="Power BI",
        category="Analytics",
        aliases=["power bi"],
        industries=["data", "finance", "healthcare"],
        prerequisites=["SQL"],
    ),
    SkillDefinition(
        name="Tableau",
        category="Analytics",
        aliases=["tableau"],
        industries=["data", "finance", "healthcare"],
        prerequisites=["SQL"],
    ),

    # --- Domain-specific: Finance / Healthcare / Law ---
    SkillDefinition(
        name="Quantitative Finance",
        category="Finance",
        aliases=["quantitative finance", "quant finance", "quant"],
        industries=["finance"],
        prerequisites=["Python", "SQL"],
    ),
    SkillDefinition(
        name="FHIR",
        category="Healthcare",
        aliases=["fhir", "hl7 fhir"],
        industries=["healthcare"],
        prerequisites=[],
    ),
    SkillDefinition(
        name="HIPAA Compliance",
        category="Healthcare",
        aliases=["hipaa", "hipaa compliance"],
        industries=["healthcare"],
        prerequisites=[],
    ),
    SkillDefinition(
        name="Legal Research",
        category="Law",
        aliases=["legal research"],
        industries=["law"],
        prerequisites=[],
    ),
    SkillDefinition(
        name="E-discovery",
        category="Law/Technology",
        aliases=["ediscovery", "e-discovery"],
        industries=["law", "technology"],
        prerequisites=["SQL"],
    ),
]

# Quick helper: build alias → definition mapping
ALIAS_TO_SKILL: dict[str, SkillDefinition] = {}
for sd in SKILLS_TAXONOMY:
    for a in sd.aliases:
        ALIAS_TO_SKILL[a.lower()] = sd
