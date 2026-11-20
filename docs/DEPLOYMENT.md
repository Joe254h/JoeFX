# Local first, domain later

1. Use the supplied Windows setup/start scripts. Open http://127.0.0.1:8765 on the same computer. Keep the app and MetaTrader on that computer; the bridge intentionally accepts only loopback requests.
2. Research and demo on your existing computer first. Sleep, power loss and an offline terminal stop automation; local software cannot remove those dependencies. Server-side protective stops stay with the broker, subject to the broker's execution conditions.
3. For personal remote viewing later, prefer a private authenticated VPN to this Windows machine. Do not forward port 8765 on a router or expose this development service to the internet.
4. Before a public domain, build a separate HTTPS front end and authenticated gateway with MFA, access logging, backups and rate limits. Keep the execution service and bridge private. A domain is only an address; it does not provide these controls.
5. A Windows VPS can host the terminal and private execution service. Compare its actual recurring cost against account equity. Free static hosting can host a brochure or public documentation, but it cannot reliably run a Windows MetaTrader terminal. Free cloud plans can sleep and are unsuitable for claiming unattended execution availability.
6. The linked Vercel project runs a **hosted research demo** (`main.py`). It has no terminal bridge, no demo arming, no automation and temporary state; see [VERCEL.md](VERCEL.md). Keep Vercel Deployment Protection on. It is not a way to run the execution service remotely.

Domain ideas to check for availability when needed: joefx.app, joefx.trade, joetradinglab.com. Availability and prices have not been checked or reserved. No domain purchase or cloud deployment is needed for the delivered localhost application.

Do not put broker passwords, the bridge key, `.runtime`, account exports or environment secrets in Git. Regenerate the bridge key after any exposure. Review licensing and provider terms before redistributing data or running a hosted multi-user service.
