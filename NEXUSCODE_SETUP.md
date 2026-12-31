# DOSEANCHOR — NexusCode setup

1. Open the DOSEANCHOR project folder in the NexusCode workspace.
2. Open the integrated terminal from the project root.
3. Confirm Python is available with `python3 --version` (or `python --version` on systems that use that command).
4. Install dependencies in an environment that permits package installation:

   `python3 -m pip install -r requirements.txt`

5. Start the app:

   `python3 -m streamlit run app.py --server.address 0.0.0.0 --server.port 8501`

6. Use NexusCode Web View or forwarded port 8501 if the workspace provides port forwarding.
7. Load the synthetic sample with its DEMO-001 case reference on Overview, open Reconciliation, and run the review.

## If installation is blocked

Some hosted workspaces restrict internet access or system package installation. Do not repeatedly try privileged apt commands or system-wide pip installs. Run the project in a Python environment where dependencies can be installed, or use the event workspace's supported dependency setup. The app requires Streamlit and pandas; Python alone is not enough to launch the web interface.

This guide assumes a workspace with network/package access. Do not present the prototype as live until the Streamlit app has started and opened in Web View.
