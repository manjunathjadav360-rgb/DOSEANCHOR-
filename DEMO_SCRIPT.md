# DOSEANCHOR — Round 3 demo script

Target length: about 90 seconds. Show the working app, not slides alone.

## Before recording
- Start the Streamlit app and open it in a browser.
- Use only the bundled synthetic sample CSV. Do not enter real patient information.
- Confirm the Overview, Reconciliation, and Audit & integrity screens open.
- Keep the terminal and personal account details out of the recording.

## Demo flow and narration

**0–10 sec — Introduce the problem**

“Medication details can be recorded in different documents during a care transition. DOSEANCHOR is a prototype that helps reviewers inspect supplied medication-record CSVs and keep a structured record of selected differences.”

**10–25 sec — Show the workspace**

“This is the DOSEANCHOR workspace. I’ll use the synthetic sample dataset included with the project. The app accepts one or more CSV files with a non-identifying case reference, medicine name, strength, date, and source columns.”

**25–50 sec — Run reconciliation**

“After loading the sample and running the review, the prototype flags blank case references, medicine labels, strengths, and record dates. It also flags different recorded strengths only when the same exact medicine label appears within the same case reference. The finding keeps the source and row context for a human reviewer.”

**50–65 sec — Explain the boundary**

“The comparison keeps separate case references apart, trims extra spaces and ignores letter case, but does not infer brand and generic equivalence or compare active ingredients. These are review flags, not clinical conclusions.”

**65–82 sec — Show ChangeTrace export**

“From Audit and integrity, I can export the source rows and a structured JSON review record. ChangeTrace adds a SHA-256 digest so a later change to the exported JSON payload can be detected. This does not prove that the source data is authentic or medically correct.”

**82–90 sec — Close**

“DOSEANCHOR is a synthetic-data prototype and is not for clinical use. Its goal is to make selected medication-record differences easier to trace and review.”

## Recording checks
- Keep the app screen readable; zoom the browser to a comfortable size.
- Do not claim AI, autonomous medication decisions, clinical validation, ABDM integration, or live hospital connectivity.
- Show the sample data and actual app behavior. Do not add fabricated user stories, patient outcomes, or performance claims.
