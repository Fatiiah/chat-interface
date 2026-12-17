from main import parse_numbered_subquestions


def test_parse_numbered_subquestions():
    text = """
    1. What is artificial intelligence?
    2. How does machine learning work?
    3. What is deep learning?
    """

    result = parse_numbered_subquestions(text)

    assert result == [
        "What is artificial intelligence?",
        "How does machine learning work?",
        "What is deep learning?"
    ]


def test_parser_handles_empty_input():
    result = parse_numbered_subquestions("")

    assert result == []