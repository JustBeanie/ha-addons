# Hyperion.NG

Hyperion.NG is installed from the official upstream release package into a
published multi-architecture Home Assistant app image. The app supports `amd64` and
`aarch64` Home Assistant systems. It uses the host network, so Home Assistant and
other devices on your network can reach Hyperion's native services directly.
Device mappings give it access to serial and SPI LED hardware.

Use the **Hyperion.NG** item in the Home Assistant sidebar for the ingress UI.
Configuration is stored in `/config` (Hyperion's user-data directory) and is
included in Home Assistant backups (hot — the app keeps running).
The app maps Home Assistant's persistent `app_config` directory to that
path, so existing Hyperion settings are retained across app restarts and image
updates.

See [README.md](README.md) for ports, SSL configuration, and upstream links.

## License

Hyperion.NG is distributed under the MIT License. See the [upstream license](https://github.com/hyperion-project/hyperion.ng/blob/master/LICENSE).
