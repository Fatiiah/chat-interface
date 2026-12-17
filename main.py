from langchain_core.prompts import PromptTemplate
from langchain_core.runnables import RunnableLambda
from langchain_google_genai import ChatGoogleGenerativeAI
from dotenv import load_dotenv

import os
import re

# Load environment variables
load_dotenv()

# Initialize Gemini
model = ChatGoogleGenerativeAI(
    model="gemini-3.5-flash-lite",
)

# 1. Decomposer Prompt

decompose_prompt = PromptTemplate.from_template(
    "Split the question into up to 3 concise sub-questions. "
    "Return them as a numbered list (1., 2., 3.), nothing else.\n\n"
    "Question:\n{question}"
)

# Connect the prompt to Gemini using LCEL
decomposer = decompose_prompt | model


def parse_numbered_subquestions(base_msg):

    content = getattr(base_msg, "content", base_msg)

    # Handle Gemini responses returned as a list
    if isinstance(content, list):
        text = "\n".join(
            item["text"] if isinstance(item, dict) else str(item)
            for item in content
            if isinstance(item, (str, dict))
        )
    else:
        text = str(content)

    text = text.strip()

    lines = re.split(r"\r?\n", text)

    subqs = []

    for line in lines:
        match = re.match(r"\s*\d+[.)]\s*(.+)$", line)

        if match:
            subqs.append(match.group(1).strip())

    if not subqs and text:
        subqs = [text]

    return subqs


# Convert the function into an LCEL Runnable
parse_subq_runnable = RunnableLambda(parse_numbered_subquestions)

# 2. Answer Prompt

answer_prompt = PromptTemplate.from_template(
    "You are a concise assistant. For the sub-question below, produce:\n"
    "Answer: <one-line answer>\n"
    "Steps:\n"
    "- <step1>\n"
    "- <step2>\n"
    "Keep it short.\n\n"
    "Sub-question: {subq}"
)

# Connect prompt to Gemini
answer_chain = answer_prompt | model

# Run answers in batch

def run_answers(subquestions):

    inputs = [{"subq": q} for q in subquestions]

    outputs = answer_chain.batch(inputs)

    parsed = []

    for out in outputs:

        content = out.content

        if isinstance(content, list):
            text = "\n".join(
                item["text"] if isinstance(item, dict) else str(item)
                for item in content
                if isinstance(item, (str, dict))
            )
        else:
            text = str(content)

        text = text.strip()

        answer_line = None
        steps = []

        for line in text.splitlines():

            if line.lower().startswith("answer:"):
                answer_line = line.split(":", 1)[1].strip()

            elif re.match(r"\s*[-•]\s+", line):
                steps.append(
                    re.sub(r"^\s*[-•]\s+", "", line).strip()
                )

        parsed.append({
            "answer": answer_line or text,
            "steps": steps or ["No steps parsed"],
            "raw": text
        })

    return parsed


# Convert function into an LCEL Runnable
run_answers_runnable = RunnableLambda(run_answers)

# 3. Combiner Prompt

combine_prompt = PromptTemplate.from_template(
    "Synthesize a single concise final answer from these numbered sub-answer blocks.\n\n"
    "Input:\n{subanswers_text}\n\n"
    "Return exactly three lines:\n"
    "1) Final Answer: <one line>\n"
    "2) Key points: - <point 1>; - <point 2>\n"
    "3) Confidence: <low/medium/high>"
)

def format_subanswers_block(ans_list):

    blocks = []

    for i, answer in enumerate(ans_list, start=1):

        blocks.append(f"{i}. Answer: {answer['answer']}")
        blocks.append("   Steps:")

        for step in answer["steps"]:
            blocks.append(f"   - {step}")

    return "\n".join(blocks)

format_runnable = RunnableLambda(
    lambda answers: {
        "subanswers_text": format_subanswers_block(answers)
    }
)

combiner = format_runnable | combine_prompt | model

def get_response_text(message):
    content = message.content

    if isinstance(content, str):
        return content

    if isinstance(content, list):
        return "\n".join(
            item["text"] if isinstance(item, dict)
            else str(item)
            for item in content
            if isinstance(item, (dict, str))
        )

    return str(content)

if __name__ == "__main__":

    question = "How can I improve the performance of an AI-powered web application?"

    result = decomposer.invoke({"question": question})

    subquestions = parse_subq_runnable.invoke(result)

    print("\nExtracted Sub-questions:")

    for q in subquestions:
        print(q)

    answers = run_answers_runnable.invoke(subquestions)

    print("\nSub-answers:")

    for i, answer in enumerate(answers, start=1):
        print(f"\n{i}. Answer: {answer['answer']}")
        print("Steps:")

        for step in answer["steps"]:
            print(f"- {step}")

    final = combiner.invoke(answers)

    print("\nFinal Synthesized Answer:")
    print(final.content)

# 4. Complete LCEL Pipeline

pipeline = (
    decomposer
    | parse_subq_runnable
    | run_answers_runnable
    | combiner
)


if __name__ == "__main__":

    questions = [
        "How can I improve the performance of an AI-powered web application?",
        "How can artificial intelligence improve healthcare delivery?"
    ]

    for i, question in enumerate(questions, start=1):

        print(f"\n{'=' * 60}")
        print(f"TEST {i}: {question}")
        print("=" * 60)

        result = decomposer.invoke({"question": question})

        subquestions = parse_subq_runnable.invoke(result)

        print("\nDecomposed Sub-questions:")

        for j, q in enumerate(subquestions, start=1):
            print(f"{j}. {q}")

        answers = run_answers_runnable.invoke(subquestions)

        print("\nSub-answers:")

        for j, answer in enumerate(answers, start=1):

            print(f"\n{j}. Answer: {answer['answer']}")
            print("Steps:")

            for step in answer["steps"]:
                print(f"- {step}")

        final = combiner.invoke(answers)

        print("\nFinal Synthesis:")
        print(get_response_text(final))