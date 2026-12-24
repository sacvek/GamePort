# GamePort · Publishing games

Open [New release](https://github.com/sacvek/GamePort/releases/new) as a maintainer. Create a unique tag such as racing-v1 and enter the game title. Attach one signed, standalone Android APK under 2 GiB and an optional PNG cover up to 5 MiB. Keep a draft until the assets are ready. Publish a regular release to update the shop. Pre-releases are excluded.

The [catalog build](https://github.com/sacvek/GamePort/actions/workflows/catalog.yml) verifies each APK and reads the package name and version. The highest versionCode per package appears in the shop. Use a higher versionCode and the same signing key for updates. Unpublish all versions to hide a game. Existing downloads are unaffected. If a build fails, fix the release and run the workflow again.

The public [catalog](https://sacvek.github.io/GamePort/) is refreshed after the workflow finishes. Only publish games and artwork you can distribute publicly.
