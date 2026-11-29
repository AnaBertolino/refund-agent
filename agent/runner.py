"""Runs one conversation against Gemini, executing function calls by hand."""
import re
import time

from google.genai import errors, types

from .tools import DECLARATIONS, Store

MAX_MODEL_CALLS_PER_TURN = 6


class DailyQuotaReached(Exception):
    pass


class Model:
    """Thin wrapper: paces requests and retries temporary errors."""

    def __init__(self, client, model, system_prompt, rpm, sleep=time.sleep):
        self.client = client
        self.model = model
        self.interval = 60.0 / rpm
        self.sleep = sleep
        self.last = 0.0
        self.requests = 0
        self.config = types.GenerateContentConfig(
            system_instruction=system_prompt,
            tools=[types.Tool(function_declarations=[
                types.FunctionDeclaration(
                    name=d["name"],
                    description=d["description"],
                    parameters=d["parameters"],
                )
                for d in DECLARATIONS
            ])],
            automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
        )

    def generate(self, history, attempts=6):
        for attempt in range(1, attempts + 1):
            wait = self.interval - (time.monotonic() - self.last)
            if wait > 0:
                self.sleep(wait)
            self.last = time.monotonic()
            self.requests += 1
            try:
                return self.client.models.generate_content(
                    model=self.model, contents=history, config=self.config
                )
            except errors.APIError as error:
                detail = str(error.details)
                if error.code == 429 and "PerDay" in detail:
                    raise DailyQuotaReached(detail) from error
                if error.code not in (429, 500, 502, 503, 504) or attempt == attempts:
                    raise
                match = re.search(r"retryDelay\W+(\d+(?:\.\d+)?)s", detail)
                delay = float(match.group(1)) + 1 if match else min(60, 5 * 2 ** attempt)
                print(f"    API error {error.code}; retrying in {delay:.0f} s")
                self.sleep(delay)
            except Exception as error:  # network problems
                if attempt == attempts or not _is_network_error(error):
                    raise
                print(f"    Network error ({type(error).__name__}); retrying")
                self.sleep(min(60, 5 * 2 ** attempt))


def _is_network_error(error):
    return type(error).__module__.split(".")[0] in ("httpx", "httpx2", "httpcore", "httpcore2")


def run_conversation(model, user_messages):
    store = Store()
    history = []
    turns = []
    for message in user_messages:
        history.append(types.Content(role="user", parts=[types.Part(text=message)]))
        turn = {"user": message, "reply": "", "calls": [], "notes": []}
        texts = []
        for _ in range(MAX_MODEL_CALLS_PER_TURN):
            response = model.generate(history)
            candidate = response.candidates[0] if response.candidates else None
            content = candidate.content if candidate else None
            parts = (content.parts if content else None) or []
            if not parts:
                reason = candidate.finish_reason if candidate else response.prompt_feedback
                turn["notes"].append(f"Empty response: {reason}")
                break
            # Keep the model content unchanged: it carries thought signatures.
            history.append(content)
            texts += [p.text for p in parts if p.text and not p.thought]
            calls = [p.function_call for p in parts if p.function_call]
            if not calls:
                break
            answers = []
            for call in calls:
                args = dict(call.args or {})
                result = store.call(call.name, args)
                turn["calls"].append({"name": call.name, "args": args, "result": result})
                answer = types.Part.from_function_response(name=call.name, response=result)
                answer.function_response.id = call.id
                answers.append(answer)
            history.append(types.Content(role="user", parts=answers))
        else:
            turn["notes"].append("Stopped: too many function calls in one turn")
        turn["reply"] = "\n".join(texts).strip()
        if not turn["reply"]:
            turn["notes"].append("No text reply")
        turns.append(turn)
    return turns
