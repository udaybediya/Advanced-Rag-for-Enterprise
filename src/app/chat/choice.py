QUESTION = {
    "type": "choice",
    "instructions": "Where can the answer be found?",
    "criteria": {
        "company_files": "in this company's own files, handbook, policies or reports",
        "public_knowledge": "in an encyclopedia, textbook or public website",
        "no_lookup": "nowhere, it is a greeting, thanks or a creative request",
    },
}
# Low on purpose: a needless search is better than a made-up answer about the company.
# Measured together with the exact wording above, so measure again if either changes.
SEARCH_LIMIT = 0.1


def needsRag(message, choice_model):
    """Ask the choice model whether the company documents are needed. If unsure, they are."""
    try:
        answer = choice_model.predict(message, {"place": QUESTION})["answers"]["place"]
        return answer["probabilities"]["company_files"] >= SEARCH_LIMIT
    except Exception as e:
        print(f"The choice model failed, searching the documents: {e}")
        return True
