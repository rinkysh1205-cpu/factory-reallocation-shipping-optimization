# Factory Reallocation & Shipping Optimization Recommendation System
## Nassau Candy Distributor | Unified Mentor – Data Analyst Internship

### Run locally
1. Install Python 3.10 or newer.
2. Open a terminal in this project folder.
3. Run `pip install -r requirements.txt`.
4. Run `streamlit run app/app.py`.

### Train predictive models
Run `python src/train_shipping_models.py`.
The script deliberately stops if multi-year shipping durations are present. After checking and correcting the source dates, rerun. `--allow-suspicious-dates` exists only for exploratory demonstration and should not be used for business decisions.

### Important limitations to resolve
- The transaction CSV has no factory-origin field. Current factory assignments are joined from the product-factory mapping supplied in the project brief.
- No customer destination coordinates, route distances, factory capacities, factory-specific processing times, or shipping cost per route are included.
- Factory reassignment impact is therefore presented as a scenario framework, not a validated causal prediction.
- The supplied order/ship dates produce unusually long lead times. Verify date formats and source date correctness before interpreting model results.
- No fabricated model scores, predicted savings, or recommended factory winners are included.

### Project folders
- `data/`: original and processed data
- `app/`: Streamlit application
- `src/`: reproducible modelling script
- `reports/`: research paper and executive summary
- `outputs/`: EDA charts and summary tables
- `video_scripts/`: presentation scripts
