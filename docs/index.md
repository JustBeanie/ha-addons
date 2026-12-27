---
template: home.html
title: Beanie's Home Assistant Apps
description: Self-hosted apps (add-ons) for Home Assistant OS and Supervised installs
hide:
  - navigation
  - toc
hero:
  title: |
    Beanie’s
    Home Assistant
  accent: Apps
  text: Four self-hosted apps (add-ons) for docs, ambient light, radio pages and building automation.
  size: [1945, 809]
  layers: # scripts/gen_banner.py makes them
    - images/sky.webp
    - images/range.webp
    - images/forest.webp
    - images/cabin.webp
  actions:
    - label: Install an app
      url: install/
    - label: See the apps
      url: "#apps"
---

<section class="guide-block" id="apps" markdown>

## Find the four apps

Each app has a place in the picture above: the book, the screen, the radio tower and the box on the wall.

<!-- shelf -->

</section>

<section class="guide-row" markdown>
<div markdown>

## Add the repository once

After that, all four apps are in your app store, and their updates show up in Home Assistant like any other.

[Read the install steps](install.md)

</div>
<div markdown>

[![Add this repository to my Home Assistant](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2FJustBeanie%2Fha-addons)

Or add it by hand. In **Settings → Apps → App store**, open the **⋮** menu, choose **Repositories** and paste:

```text
https://github.com/JustBeanie/ha-addons
```

</div>
</section>

<section class="guide-block closing" markdown>

## Before you install

<dl class="facts">
<div><dt>Home Assistant</dt><dd>You need Home Assistant OS or a Supervised install. Container and Core installs can’t run apps.</dd></div>
<div><dt>Hardware</dt><dd>Every app runs on amd64 and aarch64, which includes a Raspberry Pi 4 or 5. 32-bit ARM isn’t supported.</dd></div>
<div><dt>Images</dt><dd>Each app is a prebuilt, signed image, so your Home Assistant host has nothing to compile.</dd></div>
</dl>

Something not working? See [Troubleshooting](troubleshooting.md).

</section>
