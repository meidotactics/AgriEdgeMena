# Plant health training plan

## Data and scope
The four-page report defines a binary classifier for six numeric measurements. If users type values, parse and validate the six fields before inference. Free-form symptom descriptions have no labeled examples here.

- Raw_Dataset/archive/plant_moniter_health_data.csv contains 1,000 simulated examples, including 174 unhealthy (0) and 826 healthy (1).
- Analysis_and_Cleaning_to_Final/Dataset_Analysis-checkpoint.ipynb documents exploratory work.
- Both the root workbook and Cleaned_Dataset workbook contain only Training_Data. The report also describes a Cleaned_Data tab that is absent. Use the workbooks as references and never concatenate them.
- Use Temperature_C, Humidity_%, Soil_Moisture_%, Soil_pH, Nutrient_Level and Light_Intensity_lux. Exclude Plant_ID and Health_Score. Confirm nutrient units before collecting field data.

## First experiment
1. Create a Python virtual environment with pandas, scikit-learn and joblib. Record package versions and seed 42. Check raw schema, missing values, duplicates, finite measurements and binary labels. Mark moisture outside 0-100 as missing (Plant_25 and Plant_896). Preserve the original files.
2. Reserve a stratified 20% test set (about 35 unhealthy cases). Save split IDs. Fit mean imputation on each training fold only, since the workbooks use the overall mean. Standardize for logistic regression.
3. On the remaining 800 rows use stratified five-fold cross-validation. Compare constant predictions, logistic regression, a shallow decision tree and random forest. Try default and balanced class weights. Evaluate unhealthy as the positive event using P(status=0).
4. Compare average precision against the unhealthy prevalence (~0.174), ROC-AUC against 0.5, and fold variability. Use validation predictions to compare thresholds at several alert volumes. Prioritize unhealthy recall within an agreed false alarm budget. Until that budget is known, show tradeoffs and use unhealthy F2 for a provisional choice.
5. Freeze model and threshold before testing. Refit on all training rows and evaluate once. Report confusion matrix, missed unhealthy plants, false alarms, precision, recall, F1, accuracy, average precision and ROC-AUC. Include uncertainty given the small minority sample.
6. If performance is near chance, investigate how simulated labels were generated and collect independently labeled measurements. Otherwise save the fitted pipeline, feature order, units, label mapping, threshold and metrics. Test on independent real plants before deployment.
