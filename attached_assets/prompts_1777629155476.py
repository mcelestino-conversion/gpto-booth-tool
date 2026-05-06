import os

PROMPTS_DIR = os.path.join(os.path.dirname(__file__), "prompts")


def load_prompt(prompt_name: str) -> str:
    """
    Load a prompt file from the /prompts directory by name.
    prompt_name should be the filename without the directory prefix,
    e.g. "01_appraisal.txt".
    Raises FileNotFoundError with a clear message if the file is missing.
    """
    path = os.path.join(PROMPTS_DIR, prompt_name)
    if not os.path.isfile(path):
        raise FileNotFoundError(
            f"Prompt file not found: {path!r}. "
            f"Place the file at artifacts/gpto-appraisal/prompts/{prompt_name}"
        )
    with open(path, "r", encoding="utf-8") as f:
        return f.read()
