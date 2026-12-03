# Installation and removal

## HACS

[![Open your Home Assistant instance and open this repository in HACS.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=pixelspringer&repository=ai-briefing-home-assistant&category=integration)

Or manually in HACS:

1. Add `https://github.com/pixelspringer/ai-briefing-home-assistant` as a custom repository of type "Integration".
2. Download "AI Briefing".
3. Restart Home Assistant.

## Manual

Copy the folder `custom_components/ai_briefing` from the [latest release](https://github.com/pixelspringer/ai-briefing-home-assistant/releases) to `config/custom_components/ai_briefing` and restart Home Assistant.

## Add the integration

[![Open your Home Assistant instance and start setting up AI Briefing.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=ai_briefing)

Or go to *Settings → Devices & services → Add integration → AI Briefing* and choose the AI Task entity that writes all briefings. Leave it empty to use the default entity for data generation tasks from the AI suggestions settings of Home Assistant.

AI Briefing can only be added once. All briefings live in this one entry: the integration page lists every briefing as its own device, and **Add briefing** creates one for a person or a group of people (see [Setup](setup.md)).

![Integration page with two briefings](assets/screenshots/integration-light.png#only-light)
![Integration page with two briefings](assets/screenshots/integration-dark.png#only-dark)

## Removal

**Remove a single briefing:** on the integration page, open the three-dot menu of the briefing and choose *Delete*. Its device and entities are removed.

**Remove the integration:**

1. Go to *Settings → Devices & services → AI Briefing*, open the three-dot menu of the entry and choose *Delete*. All briefings, devices and entities as well as the [repair notices](troubleshooting.md#repairs) of AI Briefing are removed.
2. With HACS: open AI Briefing in HACS, choose *Remove* from the three-dot menu and restart Home Assistant. Without HACS: delete `config/custom_components/ai_briefing` and restart.

What stays behind and has to be cleaned up by hand if you no longer need it:

- dashboard cards, automations and scripts that use the entities or the action `ai_briefing.generate`,
- the `logger` entry for `custom_components.ai_briefing`, if you added one to `configuration.yaml`,
- the recorded history of the entities, until the recorder purges it,
- the AI Task integration itself, which AI Briefing only uses.
