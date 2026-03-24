# Objective Interpretations

- Best AI lag correlation: {'feature': 'ai_search_lag_6', 'lag': 6, 'correlation': np.float64(-0.1049047037341728)}
- AI vs Hardware correlation comparison: [{'feature': 'hardware_search_composite', 'correlation': np.float64(0.010327420506701884)}, {'feature': 'ai_search_composite', 'correlation': np.float64(0.003214622322684732)}]
- WWDC event study windows computed: [{'window_days': 30, 'aapl_return': np.float64(0.2925958088172831), 'sp500_return': np.float64(0.06415146871365995), 'excess_return': np.float64(0.22844434010362313)}, {'window_days': 60, 'aapl_return': np.float64(0.28866692329429755), 'sp500_return': np.float64(0.0685237448004079), 'excess_return': np.float64(0.22014317849388965)}, {'window_days': 90, 'aapl_return': np.float64(0.26372533314426794), 'sp500_return': np.float64(0.20550810161054778), 'excess_return': np.float64(0.05821723153372016)}]
- Average acquisition CAR: 0.0313
- R&D vs year-end close correlation: 0.8969
- Model comparison: [{'model': 'A', 'features': 'ai_search_lag_1,ai_search_lag_2,ai_search_lag_3,ai_search_lag_6,ai_search_lag_12', 'r2': -8539.256896167542, 'mae': 2.9656280047127446}, {'model': 'B', 'features': 'hardware_search_lag_1,hardware_search_lag_2,hardware_search_lag_3', 'r2': -0.2779231149987911, 'mae': 0.0549850292830486}]
- Divergence months count: 1