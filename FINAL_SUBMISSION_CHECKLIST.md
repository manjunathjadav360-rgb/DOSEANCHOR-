# OpenVerse '26 — Round 3 submission checklist

## Project readiness
- [ ] The app launches successfully in the chosen hosted environment.
- [ ] Overview, Reconciliation, and Audit & integrity screens have each been opened.
- [ ] The synthetic sample loads and the review produces the expected flags.
- [ ] A multi-file review keeps each finding linked to its source filename and CSV line.
- [ ] A batch containing an invalid CSV is rejected as a whole; no partial review is generated.
- [ ] A valid audit JSON export passes integrity verification.
- [ ] A changed audit JSON file fails integrity verification.
- [ ] No real patient data or personal information appears in the demo.

## Submission assets
- [ ] Record the working demo using DEMO_SCRIPT.md as the run sheet.
- [ ] Add the demo video to the public-view Drive folder.
- [ ] Add the final project report PDF.
- [ ] Add useful screenshots and any supporting notes.
- [ ] Set the Drive folder to “Anyone with the link can view”.
- [ ] Include the public GitHub repository link.
- [ ] Include the actual live demo URL after deployment and browser verification.
- [ ] Paste all required links into the OpenVerse Round 3 submission form.
- [ ] Save the submission confirmation or receipt.

## Final accuracy check
Describe DOSEANCHOR as a prototype for CSV-based medication-record review. State that it flags blank case references, medicine labels, strengths and dates, and different strengths attached to the same exact medicine label within one case reference. Mention that the app requires a non-identifying case_ref to keep cases separate. State that the data is synthetic and the prototype is not clinically validated or for clinical use.

Do not describe the current build as a clinical decision-support system, an autonomous medication reconciliation engine, or a connected hospital platform.
