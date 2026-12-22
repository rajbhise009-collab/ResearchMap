"""Libraries approved 2026-12-20 (docs/library-proposals-2026-12.md) and the two reserves.

Every rubric here needs BOTH sides near each other: the named construct (anchor_terms) and an outcome it is
studied against (topic_terms), in the title or within co_window words. strong_topic_terms and pair_terms stay
empty on purpose: with them, the shared classifier keeps a paper that has ONLY an outcome word as borderline, which
is why minimum wage, deep RL and microplastics failed their blind audits (docs/findings/domain-selection-2026-10-09.md).
Terms are whole-word matches (corpus.multi_domain._co_occurs_within), so word forms are listed out.
"""
from __future__ import annotations

from backend.app.corpus.domain_config import DomainConfig

_HARD_SCIENCE = ("chemistry", "materials science", "physics and astronomy", "chemical engineering", "energy",
                 "earth and planetary sciences", "mathematics", "veterinary")

STEREOTYPE_THREAT = DomainConfig(
    slug="stereotype-threat",
    name="Stereotype threat",
    seed_filter=('title_and_abstract.search:("stereotype threat" OR "stereotype lift"),'
                 'type:article|preprint,publication_year:>1994'),
    anchor_terms=("stereotype threat", "stereotype-threat", "stereotype threats", "stereotype lift",
                  "threat of stereotypes", "stereotype-threatened", "stereotype-based threat"),
    topic_terms=("performance", "performances", "underperformance", "performed", "perform", "achievement", "test",
                 "tests", "testing", "scores", "math", "mathematics", "academic", "memory", "cognitive", "women",
                 "girls", "minority", "older", "effect", "effects", "engagement", "belonging", "anxiety", "intervention",
                 "interventions", "meta-analysis", "replication", "participants", "students"),
    strong_topic_terms=(),
    field_denylist=_HARD_SCIENCE,
)

MODERATE_DRINKING = DomainConfig(
    slug="moderate-drinking-health",
    name="Moderate drinking and health",
    # Dose-level phrases only: bare "alcohol consumption" is a covariate in thousands of risk-factor papers.
    seed_filter=('title_and_abstract.search:("moderate drinking" OR "moderate alcohol" OR "light drinking" OR '
                 '"moderate drinkers" OR "light drinkers" OR "low-risk drinking" OR "moderate wine" OR '
                 '"low alcohol consumption" OR "alcohol in moderation"),type:article|preprint,publication_year:>1985'),
    anchor_terms=("moderate drinking", "moderate drinkers", "moderate drinker", "moderate alcohol",
                  "moderate-alcohol", "light drinking", "light drinkers", "light alcohol", "light-to-moderate alcohol",
                  "light-to-moderate drinking", "light-to-moderate drinkers", "light to moderate alcohol",
                  "light to moderate drinking", "light or moderate drinking", "light and moderate drinking",
                  "low-to-moderate alcohol", "low to moderate alcohol", "low-level alcohol", "low-risk drinking",
                  "low alcohol consumption", "low alcohol intake", "moderate wine", "moderate red wine",
                  "moderate consumption of alcohol", "moderate intake of alcohol", "alcohol in moderation",
                  "moderate beer"),
    topic_terms=("mortality", "death", "deaths", "survival", "cardiovascular", "coronary", "heart", "stroke",
                 "hypertension", "blood pressure", "atrial fibrillation", "cholesterol", "hdl", "diabetes", "insulin",
                 "cancer", "dementia", "cognitive", "cognition", "brain", "liver", "depression", "health", "risk",
                 "obesity", "weight", "bone", "inflammation", "inflammatory", "protective", "j-shaped", "u-shaped",
                 "mendelian", "pregnancy", "fibrinogen", "disease"),
    strong_topic_terms=(),
    field_denylist=_HARD_SCIENCE + ("engineering", "computer science"),
)

ULTRA_PROCESSED = DomainConfig(
    slug="ultra-processed-foods-health",
    name="Ultra-processed foods and health",
    seed_filter=('title_and_abstract.search:("ultra-processed" OR "ultraprocessed" OR "ultra processed"),'
                 'type:article|preprint,publication_year:>2008'),
    # "ultra processed" also matches typographic hyphens, which the tokenizer splits
    anchor_terms=("ultra-processed", "ultraprocessed", "ultra processed", "upf", "upfs"),
    topic_terms=("obesity", "overweight", "adiposity", "weight", "bmi", "body mass index", "mortality", "death",
                 "cardiovascular", "cardiometabolic", "metabolic", "hypertension", "blood pressure", "diabetes",
                 "cancer", "depression", "depressive", "mental", "cognitive", "dementia", "kidney", "liver",
                 "inflammation", "inflammatory", "microbiota", "microbiome", "health", "disease", "diseases",
                 "chronic", "energy intake", "diet quality", "dietary quality", "nutritional quality",
                 "nutrient", "nutrients", "caries", "asthma", "frailty", "pregnancy", "lipid", "lipids"),
    strong_topic_terms=(),
    field_denylist=("materials science", "physics and astronomy", "chemical engineering", "energy",
                    "earth and planetary sciences", "mathematics", "computer science", "engineering"),
)

REMOTE_WORK = DomainConfig(
    slug="remote-work-productivity",
    name="Remote work and productivity",
    seed_filter=('title_and_abstract.search:("remote work" OR "remote working" OR telework OR teleworking OR '
                 'telecommuting OR "work from home" OR "working from home" OR "hybrid work") AND (productivity OR '
                 'performance),type:article|preprint,publication_year:>1990'),
    anchor_terms=("remote work", "remote working", "remote workers", "remote employees", "remote-work", "telework",
                  "teleworking", "teleworkers", "teleworker", "telecommuting", "telecommuters", "telecommute",
                  "work from home", "work-from-home", "working from home", "working-from-home", "worked from home",
                  "wfh", "home working", "homeworking", "hybrid work", "hybrid working", "virtual work",
                  "working remotely", "work remotely"),
    # what the field disputes: output and performance (well-being papers count only when they also study this)
    topic_terms=("productivity", "productive", "job performance", "work performance", "employee performance",
                 "task performance", "performance", "output", "efficiency", "effectiveness", "innovation",
                 "work outcomes", "job outcomes", "organizational outcomes", "work effort", "presenteeism",
                 "work engagement"),
    strong_topic_terms=(),
    field_denylist=_HARD_SCIENCE + ("agricultural and biological sciences",
                                    "biochemistry, genetics and molecular biology"),
)

VITAMIN_D = DomainConfig(
    slug="vitamin-d-supplementation",
    name="Vitamin D supplementation and health",
    seed_filter=('title_and_abstract.search:("vitamin D supplementation" OR "vitamin D3 supplementation" OR '
                 '"cholecalciferol supplementation"),type:article|preprint,publication_year:>1995'),
    anchor_terms=("vitamin d supplementation", "vitamin d3 supplementation", "vitamin d supplements",
                  "vitamin d supplement", "cholecalciferol supplementation", "supplemental vitamin d",
                  "vitamin d treatment", "supplementation with vitamin d", "oral vitamin d"),
    topic_terms=("mortality", "death", "fracture", "fractures", "falls", "bone", "cancer", "cardiovascular", "heart",
                 "blood pressure", "diabetes", "insulin", "depression", "infection", "infections", "respiratory",
                 "asthma", "pregnancy", "muscle", "strength", "covid-19", "autoimmune", "risk", "trial", "randomized",
                 "randomised", "placebo", "outcomes", "patients"),
    strong_topic_terms=(),
    field_denylist=_HARD_SCIENCE + ("engineering", "computer science"),
)

MINDFULNESS = DomainConfig(
    slug="mindfulness-interventions",
    name="Mindfulness interventions",
    seed_filter=('title_and_abstract.search:("mindfulness-based" OR "mindfulness intervention" OR '
                 '"mindfulness training" OR "mindfulness meditation") AND (trial OR randomized OR randomised OR '
                 '"meta-analysis"),type:article|preprint,publication_year:>1995'),
    anchor_terms=("mindfulness-based", "mindfulness based", "mindfulness intervention", "mindfulness interventions",
                  "mindfulness training", "mindfulness meditation", "mindfulness program", "mindfulness programs",
                  "mindfulness programme", "mbsr", "mbct"),
    topic_terms=("depression", "depressive", "anxiety", "stress", "distress", "pain", "well-being", "wellbeing",
                 "sleep", "insomnia", "attention", "cognitive", "relapse", "burnout", "quality of life", "symptoms",
                 "mental health", "emotion regulation", "outcomes", "trial", "randomized", "randomised",
                 "meta-analysis", "efficacy", "effectiveness"),
    strong_topic_terms=(),
    field_denylist=_HARD_SCIENCE + ("engineering", "computer science"),
)

ALL = {"stereotype-threat": STEREOTYPE_THREAT, "moderate-drinking": MODERATE_DRINKING, "upf": ULTRA_PROCESSED,
       "remote-work": REMOTE_WORK, "vitamin-d": VITAMIN_D, "mindfulness": MINDFULNESS}
