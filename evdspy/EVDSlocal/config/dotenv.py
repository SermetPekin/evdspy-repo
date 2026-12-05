from pathlib import Path
import traceback

try:
    from dotenv import find_dotenv, load_dotenv

    def load_env(verbose=False):
        """Load environment variables from .env (current dir or nearest parent)."""
        dotenv_path = find_dotenv(usecwd=True) or str(Path(".") / ".env")
        if verbose:
            print(f"reading apikey from [{dotenv_path}]")
        load_dotenv(dotenv_path)

except Exception:
    print("""[solution]
          $ pip install python-dotenv 
          """)
    traceback.print_exc()

    raise ModuleNotFoundError()

