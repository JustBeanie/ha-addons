---
title: Troubleshooting
description: What to check when an app is missing, won't install or won't start
---

# Troubleshooting

<p class="lead">Start with the app's Log tab. It explains most problems.</p>

## The app isn't in the store

In the app store, open the **⋮** menu, choose **Check for updates**, and reload the page. If the apps are still missing, **Settings → System → Logs → Supervisor** shows any error from loading the repository.

## The install fails while it pulls the image

Check that your Home Assistant host can reach `ghcr.io`, and that it is an amd64 or aarch64 machine. 32-bit ARM isn't supported.

## One app isn't working

- [BACnet MQTT Gateway](apps/bacnet-mqtt-gateway/index.md#troubleshooting) has its own list of common problems.
- [HA Docs](apps/ha-docs/index.md#when-the-site-stops-updating) explains why a site stops updating.
- [Hyperion.NG](apps/hyperion-ng/index.md#ssl-configuration) covers the `The provided SSL key is invalid or not supported` error.

## Report a problem

[Open an issue](https://github.com/JustBeanie/ha-addons/issues/new/choose) and include:

- the app's name and version, and whether your machine is amd64 or aarch64
- the part of the **Log** tab that shows the problem
- your app configuration, with passwords, tokens and broker credentials removed

Found a security problem? Please [report it privately](https://github.com/JustBeanie/ha-addons/security/advisories/new) instead.
