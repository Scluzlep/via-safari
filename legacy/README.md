# Legacy updater experiment

Version-pinned migration from the user's verified 20261210 Safari APK to the supplied 20261214 Via CN APK.

- Extracts the actual old fetch, JSON parser, version test, original dialog, download click callback, MD5 and installer methods at build time. No old APK or decoded proprietary code is committed.
- Relocates obfuscated classes into a dedicated namespace. Maps dialog methods using verified field/callback roles and replaces obsolete resource references.
- Reuses Android's DownloadManager for the changed download task boundary. The original Via downloader integration and persistent task restoration are **not** migrated.
- Only the experimental workflow is triggered on this branch. It produces an unsigned APK, not a release, and never touches production signing secrets or update JSON.
- Requires both pinned APK hashes to match. Requires build and on-device tests before merging into main. The bridge uses user-initiated checking/download, MD5 verification, and a normal system install prompt. The system checks update signing compatibility.
- Known limitation: if the process is killed while downloading, the download can finish but the in-process confirmation is lost.

Do not manually run the production publishing workflow from this experimental branch.
