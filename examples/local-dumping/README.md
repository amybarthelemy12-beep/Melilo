# Local Melilo pilot: What happened after free tire drop-offs?

Try one question against two counties' public records. This is a comparison and citation test using stock OLMo 2 7B, not a trained Melilo checkpoint or the production pipeline. It does not crawl records, connect to a database, use a cloud API, or train a model.

## Run the Lemonade browser demo

This runs the same evidence packet through [Lemonade](https://lemonade-server.ai/) instead of Ollama. It uses a **stock** chat model and a fixed set of three questions, no fine-tuning, account, database, or cloud API key. The evidence summaries are original notes; the county documents stay at their official sources.

1. Install [Lemonade for Windows](https://lemonade-server.ai/docs/guide/install/) and open it. In its Models tab, download the local `Qwen3-4B-GGUF` model. Alternatively, if the Lemonade CLI is available, run `lemonade pull Qwen3-4B-GGUF`. Leave Lemonade running on port 13305. Use a local model, not a cloud provider model.
2. Open PowerShell in the root of the Melilo repository. With Python 3.10 or newer installed, run:

   ```powershell
   py -3 examples/local-dumping/lemonade_demo.py
   ```

   If Windows does not have the `py` launcher, substitute `python`. To use another locally installed instruct model, add `--model "EXACT-LEMONADE-MODEL-ID"`.
3. Open `http://127.0.0.1:8765/` in your browser. Select a question and click **Compare the evidence**. The first run may take longer. If port 8765 is busy, add `--port 8766` and use the URL printed by the script. To stop, press Ctrl+C in PowerShell.

Initial software and model downloads need internet. The demo's inference request stays on this computer; the source links open county websites. The demo reports elapsed request time, not GPU-only latency. Check the headings, dates, source IDs, and units against the rubric below. Never treat model output as a verified finding by itself.

**Record a short challenge demo:** Show the question “Did either program reduce illegal dumping?”, generate the answer, and open one official source. Briefly explain why tires collected and dumping incidents are different measures. Record the stock model and hardware you actually used. Do not call the response a trained checkpoint or the displayed elapsed time a GPU benchmark.

**Verification:** `py -3 -m unittest discover -s examples/local-dumping -p "test_lemonade_demo.py" -v` tests the loopback app and the request/response path against a simulated Lemonade server. Running the model itself requires a local Lemonade installation.

## Run the original Ollama demo on Windows

1. Install [Ollama for Windows](https://ollama.com/download/windows) and open it. Allow roughly 10 GB of free disk space for the application and model. You'll need internet for those first downloads.
2. Download the repository as a ZIP (GitHub **Code → Download ZIP**) and extract it, or pull the latest changes if you already cloned it. In File Explorer, open `examples\local-dumping` inside the extracted folder. Type `powershell` into the address bar and press Enter.
3. Run these commands:

   ```powershell
   ollama pull olmo2:7b
   .\run-demo.ps1
   ```

   If Windows blocks scripts, use the manual route below rather than changing your execution policy.

### Manual route

Run `ollama run olmo2:7b`, open [prompt.txt](prompt.txt), and paste the entire file as one message. If the terminal splits it into separate messages, type three double quotes, press Enter, paste the file, then type three double quotes on their own line and press Enter. Use `/bye` to quit.

## What a passing answer says

- **Los Angeles County:** nine events, 410 tons accepted from the public in 2024; **separately**, 167 tons of illegally dumped tires recovered by road crews.
- **Pinellas County:** 861 tires accepted at the April 18, 2026 event; 1,082 at a separate 2025 event, if mentioned. Those are tire counts, not tons.
- Both show people used free disposal. The records do not establish whether dumping went down in either county or which approach worked better. The answer cites the official records and doesn't invent numbers, dollar costs, or laws.

The included facts are original summaries with links, not copies of county documents or additions to the training corpus. The model can still get facts wrong; use the above criteria to score its answer before expanding the pilot.
