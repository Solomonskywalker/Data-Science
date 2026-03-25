# Model Comparison (Weekly)
| model | feature set | R2 | MAE |
| --- | --- | --- | --- |
| A_trends_only | AI search lags only | -0.304 | 0.028 |
| B_hardware_only | Hardware search lags only | -0.010 | 0.023 |
| C_expanded | Trends + sentiment + fundamentals + macro + market + earnings | -68.192 | 0.220 |

- Interpretation: negative R2 values indicate weak explanatory power and likely multicollinearity in the expanded feature set.
- Focus on descriptive insights, not prediction.
- Model: Linear Regression with time-based 70/30 split; metrics R2 and MAE.
- Why this model: simple, interpretable baseline to measure signal lift with limited weekly data.
