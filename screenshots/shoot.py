"""End-to-end check and screenshots of AI Briefing in a real Home Assistant.

    python screenshots/shoot.py prepare --language en --config /tmp/ha
    (start Home Assistant with /tmp/ha as config directory)
    python screenshots/shoot.py run --language en --out docs/assets/screenshots/en

"prepare" writes a config directory with fixed test data: two persons,
calendars, weather, sensors and a fake AI Task entity. "run" completes the
onboarding, sets up AI Briefing like a user would, loads every example from
examples/, fails if one of them is broken and takes the screenshots.
"""

from __future__ import annotations

import argparse
import asyncio
from datetime import UTC, datetime
import json
from pathlib import Path
import shutil
import sys
import time
from typing import Any

import aiohttp
from playwright.async_api import (
    Browser,
    Page,
    TimeoutError as PlaywrightTimeoutError,
    async_playwright,
)
import yaml

ROOT = Path(__file__).resolve().parents[1]
HERE = Path(__file__).resolve().parent
DASHBOARD = "ai-briefing-examples"
USER = {"name": "Demo", "username": "demo", "password": "demo-password-1"}
THEMES = ("light", "dark")
LOCAL_HOUR = 7

# Text of an element including all shadow roots below it
DEEP_TEXT = """(element) => {
  const text = (node) => {
    if (node.nodeType === Node.TEXT_NODE) return node.textContent;
    const children = [...(node.shadowRoot ? node.shadowRoot.childNodes : []), ...node.childNodes];
    return children.map(text).join("");
  };
  return text(element);
}"""

# Per language: Home Assistant settings and the briefings set up in the run.
# The entity IDs keep the English names in every language, so the examples
# work unchanged.
LANGUAGES: dict[str, dict[str, Any]] = {
    "en": {
        "locale": "en-US",
        "core": {"name": "Home", "country": "US", "currency": "USD"},
        "briefings": {"bedroom": "Bedroom", "linda": "Linda"},
    },
    "de": {
        "locale": "de-DE",
        "core": {"name": "Zuhause", "country": "DE", "currency": "EUR"},
        "briefings": {"bedroom": "Schlafzimmer", "linda": "Linda"},
    },
}

# Entity ID suffix per unique ID key of the AI Briefing entities
ENTITY_SUFFIXES = {
    "briefing": "",
    "generate": "_generate",
    "last_run": "_last_run",
    "prompt": "_prompt",
    "preview": "_check_data_block",
}

# Paths in the translation files of AI Briefing
EDIT_LABEL = ("config_subentries", "briefing", "initiate_flow", "reconfigure")
STEP_TITLES = ("config_subentries", "briefing", "step")


def translation(language: str, path: tuple[str, ...]) -> Any:
    """Text of the AI Briefing translations, so labels match the language."""
    file = (
        ROOT / "custom_components" / "ai_briefing" / "translations" / f"{language}.json"
    )
    value = json.loads(file.read_text(encoding="utf-8"))
    for key in path:
        value = value[key]
    return value


def morning_time_zone(now: datetime | None = None) -> str:
    """Time zone in which it is about 7 am right now.

    Appointments, weather and greeting of the fixtures assume a morning, so
    every run looks the same no matter when it starts.
    """
    now = now or datetime.now(UTC)
    offset = (LOCAL_HOUR - now.hour - (1 if now.minute >= 45 else 0)) % 24
    if offset > 14:
        offset -= 24
    # Etc/GMT zones have an inverted sign: Etc/GMT-2 is UTC+2
    return "Etc/GMT" if offset == 0 else f"Etc/GMT{-offset:+d}"


# --------------------------------------------------------------------- prepare
def prepare(language: str, config: Path) -> None:
    """Write a fresh Home Assistant config directory."""
    settings = LANGUAGES[language]
    if config.exists():
        shutil.rmtree(config)
    components = config / "custom_components"
    ignore = shutil.ignore_patterns("__pycache__")
    shutil.copytree(
        ROOT / "custom_components" / "ai_briefing",
        components / "ai_briefing",
        ignore=ignore,
    )
    shutil.copytree(
        HERE / "custom_components" / "ai_briefing_fixtures",
        components / "ai_briefing_fixtures",
        ignore=ignore,
    )
    shutil.copy(ROOT / "examples" / "automations.yaml", config / "automations.yaml")

    core = {
        **settings["core"],
        "language": language,
        "time_zone": morning_time_zone(),
        "unit_system": "metric",
        "latitude": 52.52,
        "longitude": 13.40,
        "elevation": 34,
    }
    configuration = {
        "homeassistant": core,
        "default_config": {},
        "person": [
            {"name": "Linda", "id": "linda"},
            {"name": "Joachim", "id": "joachim"},
        ],
        "logger": {
            "default": "warning",
            "logs": {"custom_components.ai_briefing": "debug"},
        },
    }
    text = yaml.safe_dump(configuration, allow_unicode=True, sort_keys=False)
    text += "automation: !include automations.yaml\n"
    (config / "configuration.yaml").write_text(text, encoding="utf-8")
    print(f"Config for {language} written to {config} ({core['time_zone']})")


# ------------------------------------------------------------- Home Assistant
class HomeAssistant:
    """Minimal REST and WebSocket client."""

    def __init__(self, session: aiohttp.ClientSession, url: str) -> None:
        """Initialise."""
        self.session = session
        self.url = url.rstrip("/")
        self.tokens: dict[str, Any] = {}
        self._ws: aiohttp.ClientWebSocketResponse | None = None
        self._id = 0

    @property
    def client_id(self) -> str:
        """OAuth client ID, the same the frontend uses."""
        return f"{self.url}/"

    @property
    def _headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.tokens['access_token']}"}

    async def wait_until_running(self, seconds: float = 600) -> None:
        """Wait until the HTTP server answers."""
        deadline = time.monotonic() + seconds
        while True:
            try:
                async with self.session.get(f"{self.url}/api/onboarding") as resp:
                    if resp.status == 200:
                        return
            except aiohttp.ClientError:
                pass
            if time.monotonic() > deadline:
                raise SystemExit(f"Home Assistant at {self.url} did not start")
            await asyncio.sleep(2)

    async def onboard(self, language: str) -> None:
        """Create the owner and finish the onboarding, or log in if done."""
        async with self.session.get(f"{self.url}/api/onboarding") as resp:
            done = {step["step"] for step in await resp.json() if step["done"]}
        if "user" in done:
            await self._token(await self._login())
            return
        async with self.session.post(
            f"{self.url}/api/onboarding/users",
            json={**USER, "client_id": self.client_id, "language": language},
        ) as resp:
            resp.raise_for_status()
            await self._token((await resp.json())["auth_code"])
        for step, body in (
            ("core_config", {}),
            ("analytics", {}),
            (
                "integration",
                {"client_id": self.client_id, "redirect_uri": self.client_id},
            ),
        ):
            await self.post(f"/api/onboarding/{step}", body)

    async def _login(self) -> str:
        """Log in with the demo user, returns an authorization code."""
        async with self.session.post(
            f"{self.url}/auth/login_flow",
            json={
                "client_id": self.client_id,
                "handler": ["homeassistant", None],
                "redirect_uri": self.client_id,
            },
        ) as resp:
            resp.raise_for_status()
            flow_id = (await resp.json())["flow_id"]
        async with self.session.post(
            f"{self.url}/auth/login_flow/{flow_id}",
            json={
                "client_id": self.client_id,
                "username": USER["username"],
                "password": USER["password"],
            },
        ) as resp:
            resp.raise_for_status()
            return (await resp.json())["result"]

    async def _token(self, code: str) -> None:
        """Exchange an authorization code for tokens."""
        async with self.session.post(
            f"{self.url}/auth/token",
            data={
                "client_id": self.client_id,
                "grant_type": "authorization_code",
                "code": code,
            },
        ) as resp:
            resp.raise_for_status()
            self.tokens = await resp.json()

    async def request(self, method: str, path: str, body: Any = None) -> Any:
        """Call the REST API and return the decoded answer."""
        async with self.session.request(
            method, f"{self.url}{path}", json=body, headers=self._headers
        ) as resp:
            if resp.status >= 400:
                raise SystemExit(f"{method} {path}: {resp.status} {await resp.text()}")
            if resp.content_type == "application/json":
                return await resp.json()
            return await resp.text()

    async def get(self, path: str) -> Any:
        """GET request."""
        return await self.request("GET", path)

    async def post(self, path: str, body: Any = None) -> Any:
        """POST request."""
        return await self.request("POST", path, body if body is not None else {})

    async def ws(self, message_type: str, **data: Any) -> Any:
        """Send a WebSocket command and return its result."""
        if self._ws is None:
            self._ws = await self.session.ws_connect(f"{self.url}/api/websocket")
            await self._ws.receive_json()
            await self._ws.send_json(
                {"type": "auth", "access_token": self.tokens["access_token"]}
            )
            if (await self._ws.receive_json())["type"] != "auth_ok":
                raise SystemExit("WebSocket authentication failed")
        self._id += 1
        await self._ws.send_json({"id": self._id, "type": message_type, **data})
        while True:
            message = await self._ws.receive_json()
            if message.get("id") == self._id and message["type"] == "result":
                break
        if not message["success"]:
            raise SystemExit(f"{message_type}: {message['error']}")
        return message["result"]

    async def flow(self, base: str, handler: Any, *steps: dict[str, Any]) -> dict:
        """Run a config or subentry flow through all steps.

        A step is either the plain user input or a callable that builds it
        from the form, e.g. to find fields named after persons.
        """
        result = await self.post(f"{base}/flow", {"handler": handler})
        for step in steps:
            if result["type"] != "form":
                raise SystemExit(f"Flow {handler} ended early: {result}")
            user_input = step(result) if callable(step) else step
            result = await self.post(f"{base}/flow/{result['flow_id']}", user_input)
        if result["type"] != "create_entry":
            raise SystemExit(f"Flow {handler} did not finish: {result}")
        return result

    async def wait_for_state(
        self, entity_id: str, seconds: float = 60, *, allow_unknown: bool = False
    ) -> dict:
        """Wait until an entity has a usable state."""
        bad = ("unavailable",) if allow_unknown else ("unavailable", "unknown")
        deadline = time.monotonic() + seconds
        while True:
            async with self.session.get(
                f"{self.url}/api/states/{entity_id}", headers=self._headers
            ) as resp:
                if resp.status == 200:
                    state = await resp.json()
                    if state["state"] not in bad:
                        return state
            if time.monotonic() > deadline:
                raise SystemExit(f"{entity_id} has no state")
            await asyncio.sleep(1)


# ----------------------------------------------------------------------- setup
def _fields(form: dict) -> list[str]:
    return [field["name"] for field in form["data_schema"]]


def _entity_input(person_entities: dict[str, list[str]], shared: list[str]):
    """User input for the "entities" step, whose fields are named after persons."""

    def build(form: dict) -> dict[str, Any]:
        user_input: dict[str, Any] = {"shared_entities": shared}
        for field in _fields(form):
            if field in person_entities:
                user_input[field] = person_entities[field]
        return user_input

    return build


def _lookahead_input(days: dict[str, int]):
    """User input for the "lookahead" step, fields are calendar names."""

    def build(form: dict) -> dict[str, Any]:
        return {
            field: {"days": days[field], "hours": 0, "minutes": 0}
            for field in _fields(form)
            if field in days
        }

    return build


async def set_up(ha: HomeAssistant, language: str) -> None:
    """Set up the fixtures and AI Briefing with two briefings."""
    settings = LANGUAGES[language]
    names = settings["briefings"]
    if await ha.get("/api/config/config_entries/entry?domain=ai_briefing"):
        print("AI Briefing is already set up, skipping the setup")
        return
    await ha.flow("/api/config/config_entries", "ai_briefing_fixtures")
    await ha.wait_for_state("ai_task.demo_ai", allow_unknown=True)
    birthdays = (await ha.wait_for_state("calendar.birthdays"))["attributes"][
        "friendly_name"
    ]
    entry = (
        await ha.flow(
            "/api/config/config_entries",
            "ai_briefing",
            {"ai_task_entity": "ai_task.demo_ai"},
        )
    )["result"]
    entry_id = entry["entry_id"]
    schedule = {
        "max_chars": 200,
        "window_hours": 12,
        "interval": "60",
        "start_time": "05:00:00",
    }
    subentries = "/api/config/config_entries/subentries"
    await ha.flow(
        subentries,
        [entry_id, "briefing"],
        {"name": names["bedroom"], "persons": ["person.linda", "person.joachim"]},
        {"addressed": ["person.linda", "person.joachim"]},
        _entity_input(
            {
                "Linda": ["calendar.linda_work", "sensor.linda_phone_battery"],
                "Joachim": ["calendar.joachim_work"],
            },
            ["weather.home", "calendar.birthdays", "binary_sensor.bedroom_window"],
        ),
        _lookahead_input({birthdays: 7}),
        schedule,
    )
    await ha.flow(
        subentries,
        [entry_id, "briefing"],
        {"name": names["linda"], "persons": ["person.linda"]},
        {"addressed": ["person.linda"]},
        _entity_input(
            {"Linda": ["calendar.linda_work", "sensor.linda_phone_battery"]},
            ["weather.home"],
        ),
        {},
        schedule,
    )
    await rename_entities(ha, entry_id, names)


async def rename_entities(ha: HomeAssistant, entry_id: str, names: dict) -> None:
    """Give every entity the English ID the examples use and enable all of them."""
    subentries = {
        sub["subentry_id"]: sub["title"]
        for sub in await ha.ws("config_entries/subentries/list", entry_id=entry_id)
    }
    slugs = {title: slug for slug, title in names.items()}
    for entity in await ha.ws("config/entity_registry/list"):
        if entity["platform"] != "ai_briefing":
            continue
        subentry_id, _, key = entity["unique_id"].partition("_")
        slug = slugs[subentries[subentry_id]]
        domain = entity["entity_id"].split(".")[0]
        changes: dict[str, Any] = {"disabled_by": None}
        target = f"{domain}.ai_briefing_{slug}{ENTITY_SUFFIXES[key]}"
        if entity["entity_id"] != target:
            changes["new_entity_id"] = target
        await ha.ws(
            "config/entity_registry/update", entity_id=entity["entity_id"], **changes
        )
    await ha.post(f"/api/config/config_entries/entry/{entry_id}/reload")
    for slug in names:
        for domain, suffix in (
            ("sensor", ""),
            ("sensor", "_prompt"),
            ("button", "_check_data_block"),
        ):
            await ha.wait_for_state(
                f"{domain}.ai_briefing_{slug}{suffix}", 120, allow_unknown=True
            )


# ---------------------------------------------------------------------- checks
async def generate(ha: HomeAssistant) -> None:
    """Fill the diagnostics, generate all briefings and check the result."""
    await ha.post(
        "/api/services/button/press",
        {"entity_id": "button.ai_briefing_bedroom_check_data_block"},
    )
    answer = await ha.post("/api/services/ai_briefing/generate?return_response", {})
    briefings = answer["service_response"]["briefings"]
    if len(briefings) != 2 or any(b.get("error") for b in briefings):
        raise SystemExit(f"Generating the briefings failed: {briefings}")
    for slug in ("bedroom", "linda"):
        state = await ha.wait_for_state(f"sensor.ai_briefing_{slug}")
        if not state["attributes"].get("markdown"):
            raise SystemExit(f"sensor.ai_briefing_{slug} has no text")
    prompt = await ha.wait_for_state("sensor.ai_briefing_bedroom_prompt")
    print(prompt["attributes"].get("data_block", ""))


def dashboard_examples() -> list[dict[str, Any]]:
    """Cards of examples/dashboard.yaml."""
    with (ROOT / "examples" / "dashboard.yaml").open(encoding="utf-8") as file:
        return [card for card in yaml.safe_load_all(file) if card]


async def check_automations(ha: HomeAssistant) -> None:
    """Every automation of examples/automations.yaml is loaded and enabled."""
    with (ROOT / "examples" / "automations.yaml").open(encoding="utf-8") as file:
        aliases = {automation["alias"] for automation in yaml.safe_load(file)}
    states = {
        state["attributes"].get("friendly_name"): state["state"]
        for state in await ha.get("/api/states")
        if state["entity_id"].startswith("automation.")
    }
    broken = {
        alias: states.get(alias) for alias in aliases if states.get(alias) != "on"
    }
    if broken:
        raise SystemExit(f"Example automations not loaded: {broken}")


async def create_dashboard(ha: HomeAssistant, cards: list[dict[str, Any]]) -> None:
    """One view per example card."""
    dashboards = await ha.ws("lovelace/dashboards/list")
    if all(d["url_path"] != DASHBOARD for d in dashboards):
        await ha.ws(
            "lovelace/dashboards/create",
            url_path=DASHBOARD,
            title="AI Briefing",
            mode="storage",
            show_in_sidebar=False,
            require_admin=False,
        )
    views = [
        {"title": f"Example {i}", "path": f"example-{i}", "cards": [card]}
        for i, card in enumerate(cards, start=1)
    ]
    await ha.ws("lovelace/config/save", url_path=DASHBOARD, config={"views": views})


async def check_log(ha: HomeAssistant) -> None:
    """No errors of AI Briefing in the log."""
    log = await ha.get("/api/error_log")
    errors = [
        line
        for line in log.splitlines()
        if "ai_briefing" in line and (" ERROR " in line or " CRITICAL " in line)
    ]
    if errors:
        raise SystemExit("Errors in the log:\n" + "\n".join(errors))


# ----------------------------------------------------------------- screenshots
class Shooter:
    """Takes screenshots in one language and theme."""

    def __init__(
        self, browser: Browser, ha: HomeAssistant, language: str, theme: str, out: Path
    ) -> None:
        """Initialise."""
        self.browser = browser
        self.ha = ha
        self.language = language
        self.theme = theme
        self.out = out
        self.zone = ""

    async def page(self, width: int, height: int) -> Page:
        """Logged in browser page."""
        context = await self.browser.new_context(
            viewport={"width": width, "height": height},
            device_scale_factor=2,
            locale=LANGUAGES[self.language]["locale"],
            timezone_id=self.zone,
            color_scheme=self.theme,  # type: ignore[arg-type]
        )
        tokens = {
            **self.ha.tokens,
            "hassUrl": self.ha.url,
            "clientId": self.ha.client_id,
        }
        await context.add_init_script(
            f"""
            const tokens = {json.dumps(tokens)};
            tokens.expires = Date.now() + tokens.expires_in * 1000;
            localStorage.setItem("hassTokens", JSON.stringify(tokens));
            localStorage.setItem("selectedLanguage", JSON.stringify("{self.language}"));
            """
        )
        return await context.new_page()

    def path(self, name: str) -> Path:
        """File name of a screenshot."""
        return self.out / f"{name}-{self.theme}.png"

    async def settle(self, page: Page) -> None:
        """Wait until the frontend has rendered."""
        await page.wait_for_load_state("networkidle")
        await page.wait_for_timeout(1500)

    async def fail(self, page: Page, name: str, message: str) -> None:
        """Keep a screenshot of the broken page for the workflow artifacts."""
        await page.screenshot(path=self.out / f"error-{name}-{self.theme}.png")
        raise SystemExit(message)

    async def example(self, page: Page, number: int) -> None:
        """Screenshot of one example card, fails if the card shows an error."""
        name = f"example-{number}"
        await page.goto(f"{self.ha.url}/{DASHBOARD}/{name}")
        card = page.locator("hui-card").first
        await card.wait_for()
        await self.settle(page)
        # Without the toolbar the margin around the card shows only background
        await page.locator("hui-root .header").evaluate_all(
            "(headers) => headers.forEach((h) => (h.style.display = 'none'))"
        )
        await page.wait_for_timeout(300)
        if await page.locator("hui-error-card").count():
            await self.fail(page, name, f"Example {number} shows an error card")
        for markdown in await page.locator("hui-markdown-card").all():
            if not (await markdown.evaluate(DEEP_TEXT)).strip():
                await self.fail(
                    page, name, f"Example {number} has an empty markdown card"
                )
        box = await card.bounding_box()
        if box is None:
            await self.fail(page, name, f"Example {number} is not visible")
            return
        margin = 16
        await page.screenshot(
            path=self.path(name),
            clip={
                "x": max(box["x"] - margin, 0),
                "y": max(box["y"] - margin, 0),
                "width": box["width"] + 2 * margin,
                "height": box["height"] + 2 * margin,
            },
        )

    async def device(self, page: Page, device_id: str) -> None:
        """Device page of the bedroom briefing."""
        await page.goto(f"{self.ha.url}/config/devices/device/{device_id}")
        await page.locator("ha-config-device-page").wait_for()
        await self.settle(page)
        await page.screenshot(path=self.path("device"))

    async def integration(self, page: Page) -> None:
        """Integration page, then steps 1 and 3 of editing the bedroom briefing."""
        await page.goto(f"{self.ha.url}/config/integrations/integration/ai_briefing")
        edit = page.get_by_role("button", name=translation(self.language, EDIT_LABEL))
        await edit.first.wait_for()
        await self.settle(page)
        await page.screenshot(path=self.path("integration"))
        await edit.first.click()
        steps = translation(self.language, STEP_TITLES)
        submit = page.locator("dialog-data-entry-flow ha-dialog-footer ha-button").last
        for number, step in enumerate(("basics", "addressing", "entities"), start=1):
            title = page.get_by_text(steps[step]["title"], exact=True)
            try:
                await title.wait_for(timeout=15000)
            except PlaywrightTimeoutError:
                await self.fail(page, "flow", f"Step {number} of the flow did not open")
            await page.wait_for_timeout(1000)
            # Clicking the title removes the focus highlight of the name field
            await title.click()
            if step != "addressing":
                await page.screenshot(path=self.path(f"flow-{step}"))
            if step != "entities":
                await submit.click()
        await page.keyboard.press("Escape")


async def device_id(ha: HomeAssistant, name: str) -> str:
    """ID of the device of a briefing."""
    for device in await ha.ws("config/device_registry/list"):
        if device["name"] == f"AI Briefing {name}":
            return device["id"]
    raise SystemExit(f"Device of {name} not found")


async def shoot(ha: HomeAssistant, language: str, out: Path, count: int) -> None:
    """Take all screenshots in light and dark mode."""
    zone = (await ha.get("/api/config"))["time_zone"]
    bedroom = await device_id(ha, LANGUAGES[language]["briefings"]["bedroom"])
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch()
        for theme in THEMES:
            shooter = Shooter(browser, ha, language, theme, out)
            shooter.zone = zone
            page = await shooter.page(480, 1200)
            for number in range(1, count + 1):
                await shooter.example(page, number)
            page = await shooter.page(1280, 860)
            await shooter.device(page, bedroom)
            await shooter.integration(page)
        await browser.close()


# ------------------------------------------------------------------------ main
async def run(language: str, url: str, out: Path) -> None:
    """Set up Home Assistant, check the examples and take the screenshots."""
    async with aiohttp.ClientSession() as session:
        ha = HomeAssistant(session, url)
        await ha.wait_until_running()
        await ha.onboard(language)
        await set_up(ha, language)
        await generate(ha)
        await check_automations(ha)
        cards = dashboard_examples()
        await create_dashboard(ha, cards)
        await shoot(ha, language, out, len(cards))
        await check_log(ha)
    print("All examples work.")


def _args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    prep = commands.add_parser("prepare", help="write the config directory")
    prep.add_argument("--language", choices=LANGUAGES, required=True)
    prep.add_argument("--config", type=Path, required=True)
    shot = commands.add_parser("run", help="set up, check and take screenshots")
    shot.add_argument("--language", choices=LANGUAGES, required=True)
    shot.add_argument("--url", default="http://localhost:8123")
    shot.add_argument("--out", type=Path, required=True)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> None:
    """Command line entry point."""
    args = _args(sys.argv[1:] if argv is None else argv)
    if args.command == "prepare":
        prepare(args.language, args.config)
    else:
        args.out.mkdir(parents=True, exist_ok=True)
        asyncio.run(run(args.language, args.url, args.out))
        for path in sorted(args.out.glob("*.png")):
            print(f"Screenshot {path}")


if __name__ == "__main__":
    main()
