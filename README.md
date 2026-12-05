# cast-check

Check a Google Cast TV from a computer, with no phone. Useful after you debloat an Android TV or Google TV, when casting from phones stops and you want to know which part broke.

Two scripts:

| Script | What it checks |
|---|---|
| `castauth.py` | Asks the TV for its Cast device certificate, as a phone does before it casts. Prints each certificate's dates, checks that each one signs the next, and checks the TV's signature over a fresh nonce. |
| `castlaunch.py` | Starts a Cast receiver app on the TV, prints the result, then stops it. The TV shows a Cast screen for about 2 seconds. |

Both talk to port 8009 on the TV. They need Python and [uv](https://docs.astral.sh/uv/). No adb, no account, nothing installed on the TV.

## Use

Run them from this folder (both import `cast_proto.py`):

```bash
uv run castauth.py <tv ip>
```

```bash
uv run castlaunch.py <tv ip> 674A0243
```

Find Cast devices on your network (macOS):

```bash
dns-sd -B _googlecast._tcp local.
```

## Reading the results

`castauth.py` ends with `RESULT: signature over nonce + TLS certificate verifies with the device certificate` when the certificate is fine. A TV whose certificate is missing answers with an AuthError, and its own log shows `Cast certificates are invalid` (`ERR_CERTS_MISSING`). The script does not check the top of the chain against Google's root certificate.

`castlaunch.py` prints one of:

- `RESULT: launched '<name>'`: the receiver app runs.
- `RESULT: LAUNCH_ERROR NOT_FOUND`: the TV refuses that app id. On a TV this also happens for apps registered for speakers only; the TV log then says `the app does not support a device with a display`.
- `RESULT: no answer to LAUNCH within 25 s`: the receiver did not answer. Check that the TV is on one network only (see below).

App ids worth testing:

| App id | Receiver | Needs the internet? |
|---|---|---|
| `674A0243` | Screen Mirroring (Google Home, Cast my screen) | No, built in |
| `CC1AD845` | Default Media Receiver (the default) | Yes, loads from `www.gstatic.com` |

Other apps load their receiver page from their own site. If an app fails only in some places, run `castlaunch.py` with and without a VPN on the TV. The app id of something a phone cast shows in the TV's log as `Starting app: app_id=`.

## Things learned on a Sony BRAVIA

- A TV on Wi-Fi and Ethernet at once can break Cast my screen: the session starts, no video arrives, and it ends after about 17 seconds. Cast announces one address while the replies leave from the other. Use one network, then reboot the TV.
- Do not force-stop `com.google.android.apps.mediashell` to retest. Its receiver stays down until a reboot.

## Tested on

Sony BRAVIA VU3 (`BRAVIA_VU3_4K`), Google TV, Android 14 (firmware 60843000), from macOS. With and without a VPN on the TV.

## License

MIT
