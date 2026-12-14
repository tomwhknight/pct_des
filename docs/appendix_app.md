# Appendix: interactive model and code

The simulation is available as an interactive web app, which runs in any browser with no
installation:

**https://pctdes-xb78v8abnnxc52heko4lc4.streamlit.app/**

![QR code to the app](figures/fig3_app_qr.png)

*Figure 3. Scan to open the interactive model.*

In the app, users choose a hospital (MRI, North Manchester or Wythenshawe) and a starting point
("this hospital now", "test like MRI" or "every admission tested"). They can then change how many
admissions have a PCT within 24 hours, how often patients are re-tested, how often stop advice is
acted on, and the stop threshold. The app reports mean days on antibiotics, antibiotic days saved
per 1,000 admissions and per year, the share of courses stopped on PCT advice, and days saved per
extra patient tested, each against the hospital as it is now. A second tab compares the effect of
testing more patients with acting on more stop advice. An "About the model" tab explains the model
and how each value was derived.

The app is a proof of concept: results show how the system behaves under stated assumptions and
are not predictions. The free hosting service puts the app to sleep after a period without
visitors; if so, select "wake up" and allow about 30 seconds.

The source code, parameters and analysis scripts are available at
https://github.com/tomwhknight/pct_des. The repository contains only aggregate data.
