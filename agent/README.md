# Asset Agent (Windows EXE)

## What it does
- Prompts for `Employee Name` + `Employee ID`
- Collects laptop/system specifications
- Uploads to backend `POST {RMM_API_URL}/api/register-asset`

The agent writes a log to `%TEMP%\\asset_agent.log`.

## Configure backend URL
Place an `agent.env` file next to the built `.exe`:

```
RMM_API_URL=https://your-backend-host
```

You can copy `agent.env.example` and edit it.

## Build `agent.exe`
From the repo root:

```
cd agent
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
python build_exe.py
```

Output goes to `agent\\dist_fresh\\` with a timestamped filename.

### Build a console (debug) EXE
This keeps a console window available for troubleshooting:

```
cd agent
.\.venv\Scripts\activate
$env:RMM_AGENT_BUILD_CONSOLE="1"
python build_exe.py
```

Run the console build with:

```
.\dist_fresh\AssetScanner_v2_console_YYYYMMDD_HHMMSS.exe --no-hide-console
```

## If the EXE runs and disappears
1) Check the log file: `%TEMP%\asset_agent.log`
2) Build the console EXE (above) and run it from PowerShell so you can see the error text.
3) Confirm `agent.env` is next to the EXE and contains `RMM_API_URL=...`

## Production / staging domain
To use `https://asset-mgmt.sgtstaging.com`, set this in `agent.env` (next to the EXE):

```
RMM_API_URL=https://asset-mgmt.sgtstaging.com
RMM_AGENT_REQUIRE_EMPLOYEE_DETAILS=1
```

## Employee details requirement
By default, the agent requires both `Employee Name` and `Employee ID`.

To allow skipping (not recommended), set:

```
RMM_AGENT_REQUIRE_EMPLOYEE_DETAILS=0
```

You can place this in `agent.env` next to the EXE.
