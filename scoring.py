from datetime import datetime, timezone
import math
from typing import Any

from models import QualityScore, Repository


class RepositoryScorer:
    """Calculates multi-dimensional quality scores for GitHub repositories."""

    @staticmethod
    def calculate(repo: Repository, now: datetime | None = None) -> QualityScore:
        current_time = now if now is not None else datetime.now(timezone.utc)
        reasons: list[str] = []

        # 1. Activity & Maintenance (0 - 30 points)
        activity_score = 0
        if repo.pushed_at:
            delta_days = max(0, (current_time - repo.pushed_at).days)
            if delta_days <= 30:
                activity_score += 30
                reasons.append("Actively maintained (code pushed within 30 days)")
            elif delta_days <= 90:
                activity_score += 24
                reasons.append("Recently active (pushed within 3 months)")
            elif delta_days <= 180:
                activity_score += 18
                reasons.append("Moderately active (pushed within 6 months)")
            elif delta_days <= 365:
                activity_score += 12
                reasons.append("Low activity (pushed within 1 year)")
            else:
                activity_score += 4
                reasons.append(f"Stale (last pushed {delta_days // 365} year(s) ago)")
        else:
            activity_score += 5
            reasons.append("No recorded push date")

        # Open issues sanity adjustment
        stars = repo.stars or 0
        issues = repo.open_issues_and_prs or 0
        if issues > 200 and stars < 50:
            activity_score = max(0, activity_score - 5)
            reasons.append("High backlog of unresolved issues relative to stars")
        activity_score = min(30, max(0, activity_score))

        # 2. Popularity & Community Adoption (0 - 30 points)
        pop_stars = 0
        if stars > 0:
            # log10(10)=1 -> 5, log10(100)=2 -> 10, log10(1000)=3 -> 15, log10(10000)=4 -> 20
            pop_stars = min(20, int(round(math.log10(max(1, stars)) * 5.0)))

        forks = repo.forks or 0
        pop_forks = 0
        if forks > 0:
            pop_forks = min(10, int(round(math.log10(max(1, forks)) * 3.34)))

        popularity_score = min(30, max(0, pop_stars + pop_forks))
        if stars >= 500:
            reasons.append(f"Significant adoption ({stars:,} stars, {forks:,} forks)")
        elif stars >= 50:
            reasons.append(f"Growing adoption ({stars:,} stars)")

        # 3. Documentation & Transparency (0 - 25 points)
        doc_score = 0
        if repo.description and len(repo.description.strip()) >= 10:
            doc_score += 7
            reasons.append("Has informative project description")
        elif repo.description:
            doc_score += 3

        if repo.license_spdx or repo.license_key:
            doc_score += 8
            lic = repo.license_spdx or repo.license_key
            reasons.append(f"Recognized license ({lic.upper()})")
        else:
            reasons.append("Missing explicit license")

        if len(repo.topics) >= 3:
            doc_score += 5
            reasons.append(f"Tagged with {len(repo.topics)} discoverable topics")
        elif len(repo.topics) >= 1:
            doc_score += 3

        if repo.has_readme or repo.readme_preview:
            doc_score += 5
            reasons.append("Verified README documentation")
        elif (repo.size_kb or 0) > 10:
            doc_score += 3

        documentation_score = min(25, max(0, doc_score))

        # 4. Project Health & Hygiene (0 - 15 points)
        health_score = 0
        if repo.archived is False:
            health_score += 8
        elif repo.archived is True:
            reasons.append("Repository is archived by owner")

        if repo.fork is False:
            health_score += 5
            reasons.append("Original repository (not a fork)")
        elif repo.fork is True:
            health_score += 2

        if repo.created_at:
            age_days = (current_time - repo.created_at).days
            if age_days >= 30:
                health_score += 2

        health_score = min(15, max(0, health_score))

        # Overall Score & Letter Grade
        overall = activity_score + popularity_score + documentation_score + health_score
        overall = min(100, max(0, overall))

        if overall >= 90:
            grade = "A+"
            recommendation = "Top Recommendation"
        elif overall >= 80:
            grade = "A"
            recommendation = "Highly Recommended"
        elif overall >= 70:
            grade = "B"
            recommendation = "Solid Candidate"
        elif overall >= 55:
            grade = "C"
            recommendation = "Moderate Quality"
        elif overall >= 40:
            grade = "D"
            recommendation = "Needs Caution"
        else:
            grade = "F"
            recommendation = "Low Activity / Incomplete"

        if repo.archived:
            recommendation = "Archived Repository"

        return QualityScore(
            overall_score=overall,
            grade=grade,
            activity_score=activity_score,
            popularity_score=popularity_score,
            documentation_score=documentation_score,
            health_score=health_score,
            recommendation=recommendation,
            reasons=tuple(reasons),
        )


def score_repository(repo: Repository, now: datetime | None = None) -> QualityScore:
    return RepositoryScorer.calculate(repo, now=now)
