# Install the Phase 3 patch
1. Back up conflicting files, then extract this archive INTO your existing MyDrive/ResearchPilot folder (or extract locally and merge the folder contents; do not create a second nested project). Keep data/, .git/, and your learning notebook.
2. Keep src/research_pilot as the canonical namespace. The duplicate src/researchpilot and old empty src/ folders in the supplied archive are legacy, not required; do not delete until backed up and verified. Match the actual updated import path.
3. Merge .gitignore.example rules into your existing .gitignore. Do not commit data, credentials, pycache, or egg-info.
4. Open notebooks/ResearchPilot_Execution.ipynb in a fresh Colab runtime. Run setup/install, import refresh and offline regression cells first. If any error occurs, stop and inspect it; do not blindly continue.
5. Skip optional API/PDF live cells if you already have the processed 27-page paper. Run the Phase 3 selection and processing cells, check coverage=1 and over_budget=0, and run repeat-run verification. Compare the optional five-strategy table.
6. After successful verification copy the source/docs/notebook updates to D:/GitHub/research-pilot; review git status and git diff, including secrets and generated files, then commit and push from Git Bash. No local Python installation needed.
