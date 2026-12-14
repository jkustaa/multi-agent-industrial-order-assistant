"""Verify connectivity to the local Ollama server."""

import sys
import time

from ollama import Client, ResponseError


OLLAMA_HOST = "http://127.0.0.1:11434"
MODEL_ID = "qwen2.5:3b"


def main() -> int:
    """Check the local model server and run a test inference."""

    print("=== Ollama Connection Test ===")
    print(f"Host: {OLLAMA_HOST}")
    print(f"Model: {MODEL_ID}")

    client = Client(
        host=OLLAMA_HOST,
        timeout=120.0,
        trust_env=False,
    )

    try:
        response = client.list()

        available_models = [
            model.model for model in response.models
        ]

        print("\nAvailable models:")

        for model in available_models:
            print(f"  - {model}")

        if MODEL_ID not in available_models:
            print(f"\nError: Model {MODEL_ID} is not installed.")
            return 1

        print("\nLocal server connection successful.")
        print("Running test inference...")

        start_time = time.perf_counter()

        result = client.chat(
            model=MODEL_ID,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are an industrial order assistant. "
                        "Answer briefly and accurately."
                    ),
                },
                {
                    "role": "user",
                    "content": (
                        "A customer orders 15 pressure sensors. "
                        "What product and quantity did they request?"
                    ),
                },
            ],
            options={
                "temperature": 0,
                "num_ctx": 2048,
                "num_predict": 100,
            },
        )

        elapsed_time = time.perf_counter() - start_time

        answer = result.message.content

        if not answer or not answer.strip():
            print("Error: The model returned an empty response.")
            return 1

        print("\n=== Model Response ===")
        print(answer)

        print("\n=== Performance ===")
        print(f"Elapsed time: {elapsed_time:.2f} seconds")
        print(f"Input tokens: {result.prompt_eval_count}")
        print(f"Output tokens: {result.eval_count}")

        if result.eval_count and result.eval_duration:
            tokens_per_second = (
                result.eval_count / (result.eval_duration / 1e9)
            )
            print(f"Generation speed: {tokens_per_second:.2f} tokens/s")

        print("\nInference completed successfully.")
        return 0

    except ConnectionError as error:
        print(f"\nConnection error: {error}")
        print("Ensure that the local Ollama server is running.")
        return 1

    except ResponseError as error:
        print(f"\nOllama API error: {error}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
