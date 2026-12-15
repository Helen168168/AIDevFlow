from backend.app.code_review.schema.task import CodeReviewReport


def quality_gate_reasons(report: CodeReviewReport) -> list[str]:
    reasons = [
        f'{item.code_location}: {item.problem_and_impact}'
        for item in report.suggestions
        if item.handling_level == 'blocking'
    ]
    reasons.extend(f'{item.path}: review incomplete ({item.reason})' for item in report.unreviewed_files)
    return reasons
