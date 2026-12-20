import re
from collections import Counter
from itertools import combinations
from typing import Any, Dict, List, Set

import networkx as nx

from backend.app.ml.hybrid_ranker import parse_skills

# Curated vocabulary extracted from both skills_required and description
KNOWN_SKILLS = [
    "python", "java", "javascript", "typescript", "c++", "c#", "go", "rust", "php", "ruby", "scala", "kotlin",
    "sql", "mysql", "postgresql", "mongodb", "redis", "oracle", "nosql", "snowflake", "elasticsearch",
    "machine learning", "deep learning", "nlp", "computer vision", "data science", "data analytics",
    "tensorflow", "pytorch", "scikit-learn", "sklearn", "pandas", "numpy", "spark", "hadoop", "airflow",
    "react", "angular", "vue", "node.js", "django", "flask", "fastapi", "spring", "spring boot", "graphql", "rest api",
    "aws", "azure", "gcp", "docker", "kubernetes", "terraform", "jenkins", "ci/cd", "linux", "git",
    "excel", "power bi", "tableau", "etl", "selenium", "testing", "qa", "devops", "agile", "scrum",
    "html", "css", "bootstrap", "sap", "salesforce", "jira", "communication", "sales", "marketing", "finance", "hr",
]

SOFT_SKILLS_STOPWORDS = {"communication", "testing", "agile", "scrum"}


def extract_skills_from_job(job: Dict[str, Any]) -> List[str]:
    """Combines parsed skills_required with vocabulary matches from description."""
    found: Set[str] = set()

    # 1. Include any clean comma/pipe-delimited skills from skills_required
    for s in parse_skills(job.get("skills_required", "")):
        if len(s) <= 30:  # skip long category sentences
            found.add(s)

    # 2. Scan role + skills_required + description for known technical/domain skills
    text = f"{job.get('role', '')} {job.get('skills_required', '')} {job.get('description', '')}".lower()
    for skill in KNOWN_SKILLS:
        if re.search(rf"(?<!\w){re.escape(skill)}(?!\w)", text):
            found.add(skill)

    return sorted(found)


class SkillGraph:
    def __init__(self, jobs_data: List[Dict[str, Any]]):
        """
        Builds an undirected weighted skill co-occurrence graph from jobs_data.
        Edge weight = number of job postings requiring both skills together.
        """
        self.jobs_data = jobs_data
        self.graph = nx.Graph()
        self.skill_counts: Counter = Counter()

        for job in jobs_data:
            skills = extract_skills_from_job(job)
            for s in skills:
                self.skill_counts[s] += 1
                if not self.graph.has_node(s):
                    self.graph.add_node(s, count=0)
                self.graph.nodes[s]["count"] += 1

            for s1, s2 in combinations(skills, 2):
                if self.graph.has_edge(s1, s2):
                    self.graph[s1][s2]["weight"] += 1
                else:
                    self.graph.add_edge(s1, s2, weight=1)

    def stats(self) -> Dict[str, int]:
        return {
            "total_unique_skills": self.graph.number_of_nodes(),
            "total_cooccurrence_edges": self.graph.number_of_edges(),
        }

    def infer_adjacent_skills(
            self,
            known_skills: List[str],
            top_k: int = 8,
            exclude_soft_skills: bool = True,
    ) -> List[Dict[str, Any]]:
        normalized = {s.strip().lower() for s in known_skills if s.strip()}
        candidate_scores: Counter = Counter()
        via_map: Dict[str, set] = {}

        for skill in normalized:
            if not self.graph.has_node(skill):
                continue
            for neighbor in self.graph.neighbors(skill):
                if neighbor in normalized:
                    continue
                if exclude_soft_skills and neighbor in SOFT_SKILLS_STOPWORDS:
                    continue
                weight = self.graph[skill][neighbor]["weight"]
                candidate_scores[neighbor] += weight
                via_map.setdefault(neighbor, set()).add(skill)

        results = []
        for skill, score in candidate_scores.most_common(top_k):
            results.append(
                {
                    "skill": skill,
                    "cooccurrence_score": int(score),
                    "connected_to": sorted(via_map[skill]),
                    "job_frequency": int(self.skill_counts[skill]),
                }
            )
        return results

    def suggest_pivots(
            self, current_skills: List[str], target_role: str, top_k_skills: int = 6
    ) -> Dict[str, Any]:
        role_query = target_role.strip().lower()
        normalized_current = {s.strip().lower() for s in current_skills if s.strip()}

        matching_jobs = [
            job for job in self.jobs_data if role_query in job.get("role", "").lower()
        ]

        if not matching_jobs:
            return {
                "target_role": target_role,
                "matching_jobs_found": 0,
                "current_skills_matched": [],
                "recommended_skills_to_learn": [],
            }

        target_skill_counter: Counter = Counter()
        for job in matching_jobs:
            for s in extract_skills_from_job(job):
                target_skill_counter[s] += 1

        matched = []
        missing = []
        total_jobs = len(matching_jobs)

        for skill, count in target_skill_counter.most_common():
            entry = {
                "skill": skill,
                "frequency_in_role": count,
                "coverage_pct": round((count / total_jobs) * 100, 1),
            }
            if skill in normalized_current:
                matched.append(entry)
            else:
                missing.append(entry)

        return {
            "target_role": target_role,
            "matching_jobs_found": total_jobs,
            "current_skills_matched": matched[:top_k_skills],
            "recommended_skills_to_learn": missing[:top_k_skills],
        }