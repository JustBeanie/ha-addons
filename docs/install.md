---
title: Install
description: Add the repository to Home Assistant and install an app
---

# Install

<p class="lead">Add the repository once, then install the apps you want from the app store.</p>

You need Home Assistant OS or a Supervised install on an amd64 or aarch64 machine. Container and Core installs can't run apps.

## 1. Add the repository

[Add it to my Home Assistant](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2FJustBeanie%2Fha-addons){ .md-button .md-button--primary }

Or add it by hand. Go to **Settings → Apps → App store**, open the **⋮** menu, choose **Repositories** and paste:

```text
https://github.com/JustBeanie/ha-addons
```

If the apps don't show up straight away, choose **Check for updates** in the same menu.

## 2. Install an app

Open the app in the store and click **Install**. Read its guide before you start it, because some apps need settings first:

| App | Before the first start |
|---|---|
| [HA Docs](apps/ha-docs/index.md) | Set `repository` to the Git repository you want to publish |
| [Hyperion.NG](apps/hyperion-ng/index.md) | Nothing. Set up your lights in its web interface |
| [ToneWatch](apps/tonewatch/index.md) | Review `mqtt_mode`. The app is experimental |
| [BACnet MQTT Gateway](apps/bacnet-mqtt-gateway/index.md) | Have an MQTT broker, such as the Mosquitto broker app |

## 3. Start it

Click **Start**, then look at the **Log** tab for errors. Each app opens from its own page, and you can add it to the sidebar there.

## Update

Home Assistant offers a new version when there is one. Each app has a changelog that says what is different.
