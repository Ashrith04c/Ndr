# ReDeliver AI · Presenter guide

[README](README.md) · [Public training desk](https://redeliver-app.onrender.com/) · [TMS test evidence](docs/results.md)

## Choose your starting point

**Fastest demo without installing anything** — Open the public training desk. Allow time for the server to wake up and finish its first scan. Use synthetic details only. The local simulator is the safest place to practice as it leaves the shared sandbox unchanged.

**Full project on Windows** — Open the repository folder in VS Code. In PowerShell, run the following from the folder containing `start.cmd`.

```powershell
.\start.cmd
```

On the first run, the script prepares the Python environment, installs dependencies, creates a missing `.env` from the example and builds the interface. Open [the full desk](http://127.0.0.1:3182/). The first launch needs network access to install packages. Node.js 24 and Python 3.13 must be available on PATH.

**Standalone sample dashboard** — With Node.js 24, run this instead if you only need the seven dashboard pages.

```powershell
npm run dev
```

Open [the sample dashboard](http://127.0.0.1:3181/). This command builds the demo before starting it. Use `npm run demo` only after the build exists. The first API request initializes 2,000 sample records. Local edits persist in `reference.sqlite`. The sample dashboard simulates courier actions and sends no WhatsApp messages.

## Three-minute walkthrough

| Time | Screen | What to show |
|---|---|---|
| 0:00 | Overview | Explain the difference between a failed delivery, a rescue and a return. Point out that simulated replies and confirmed WhatsApp contacts have separate counts. |
| 0:20 | NDR Management | Filter by a failure reason, find a shipment by its tracking number (AWB) and open its history if using the sandbox. |
| 0:40 | Live Conversations | Read the proposed action. Show how an operator can take over a conversation and later resume automation. |
| 1:05 | Shipments | Follow the same AWB and check the courier status. An updated address can still have an open NDR. |
| 1:20 | Analytics & Reports | Show protected COD value, estimated return freight and CSV export. Explain that a scheduled delivery can still fail. |
| 1:35 | AI Agent Performance | Review the outcome breakdown and cases that need attention. |
| 1:45 | Settings | Show the prepaid option. The WABA field alone cannot connect WhatsApp. Saving the outreach delay does not start web chats automatically. |
| 2:00 | Chat Simulator · 3182 | Select a sample, click **Load Sample Conversation**, then **Next message** or **Replay full**. Click **Compare** to inspect the expected outcome. |
| 2:30 | Evaluation Lab · 3182 | Choose **Run offline**. Explain the match count, incorrect writes and duplicate writes. The [recorded replay](reports/offline.json) is available if time is short. |

## Practice a customer conversation

**Sample records.** In NDR Management on 3182, select **Demo data** if the sandbox feed is visible. On 3181 the sample records are already selected. Choose a queued shipment using its checkbox, click **Trigger AI Outreach** and approve the simulation. If the selection is ineligible, open an existing active conversation instead.

**Manual simulation.** On 3182 open **Chat Simulator**, choose the language and failure reason, then **Start conversation**. Try one case at a time.

| Customer input | What to look for |
|---|---|
| `Tomorrow afternoon` | A date and slot to confirm, or a request for another day if tomorrow is Sunday. |
| `Actually, morning` | A revised proposal before confirmation. |
| `कल सुबह आइए` | A Hindi response and date validation. |
| `I don't have cash` | A prepaid offer if enabled. A payment link alone does not mean the amount was paid. |
| `STOP` | The assistant stops messaging. Use a fresh simulation for the next case. |

![Example training conversation with fictional customer details](docs/screenshots/booking.png)

**TMS sandbox.** Use a dedicated training key in `TMS_KEY`, restart the full desk, then choose **View TMS shipments** if you are in demo mode. Select **Open → Trigger AI Outreach** on an eligible row. A confirmation here can update a shared sandbox shipment. Check the date, slot and AWB first. Afterward, inspect **Shipment timeline** and **Check TMS status**. Use [the README case table](README.md#customer-cases-and-expected-outcomes) to try other outcomes.

## Common startup questions

| Symptom | What to do |
|---|---|
| Two URLs appear | Normal for `.\start.cmd`. Keep the terminal open and use 3182. There is no need to run `npm run dev` alongside it. |
| `EADDRINUSE` or desk already listening | Try the existing URL first. To restart, stop the earlier terminal with **Ctrl+C** or stop the running Compose stack. |
| Connection refused | Check that the terminal is still running and the URL matches your launch command. On another computer use the public URL. |
| SQLite experimental warning | Check for the subsequent startup message. The warning alone does not mean startup failed. |
| No TMS controls | Use 3182 and add a valid training key in `.env`. Restart after editing environment variables. Never paste keys into the browser chat or commit them. |
| New tab shows zero | Select **Open**. New counts cases detected in the last 24 hours after the initial import. |
| Syncing or Partial | A scan or closed-shipment verification is underway. Check the last successful import and pending count before starting another scan. |
| No Simulator or Evaluation Lab | Open the full desk on 3182. The standalone 3181 dashboard has seven screens. |

Stop a terminal launch with **Ctrl+C**. For Docker, run `docker compose -p ndr_graph down`. See [local setup and evaluation endpoints](README.md#run-locally) for database options and API examples.
