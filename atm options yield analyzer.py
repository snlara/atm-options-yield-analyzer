import yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime
from scipy.stats import norm

def calculate_delta(S, K, T, r, sigma):
    """Calculates Option Delta for a Put using Black-Scholes."""
    if T <= 0 or sigma <= 0: return 0
    d1 = (np.log(S / K) + (r + 0.5 * sigma**2) * T) / (sigma * np.sqrt(T))
    return norm.cdf(d1) - 1

def get_monthly_otm_puts():
    while True:
        ticker_symbol = input("\nEnter Ticker (or 'exit'): ").upper()
        if ticker_symbol == 'EXIT': break
            
        try:
            ticker = yf.Ticker(ticker_symbol)
            current_price = ticker.fast_info['last_price']
            expirations = ticker.options
            
            if not expirations:
                print("No options data found.")
                continue

            print(f"\nScanning all months for {ticker_symbol} at ${current_price:.2f}...")
            all_monthly_data = []

            for exp_date in expirations:
                # 1. Fetch data for this month
                chain = ticker.option_chain(exp_date)
                puts = chain.puts
                
                # 2. Find the strike immediately below ATM (Highest strike < Current Price)
                otm_puts = puts[puts['strike'] < current_price]
                if otm_puts.empty: continue
                
                # The 'idxmax' of strike gives us the one closest to current price
                target_put = otm_puts.loc[otm_puts['strike'].idxmax()].copy()
                
                # 3. Time Calculations
                expiry_dt = datetime.strptime(exp_date, '%Y-%m-%d')
                dte = (expiry_dt - datetime.now()).days
                if dte <= 0: dte = 1
                T = dte / 365.0
                
                # 4. Metric Calculations
                premium = (target_put['bid'] + target_put['ask']) / 2
                margin_req = (0.50 * target_put['strike']) + premium
                raw_yield = (premium / margin_req) * 100
                ann_yield = (raw_yield / dte) * 365
                
                # 5. Delta & Break-Even
                delta = calculate_delta(current_price, target_put['strike'], T, 0.045, target_put['impliedVolatility'])
                be_price = target_put['strike'] - premium

                all_monthly_data.append({
                    'Expiration': exp_date,
                    'DTE': dte,
                    'Strike': target_put['strike'],
                    'Premium': round(premium, 2),
                    'BE_Price': round(be_price, 2),
                    'Delta': round(delta, 3),
                    'Ann_Yield_%': round(ann_yield, 2),
                    'IV_%': round(target_put['impliedVolatility'] * 100, 2)
                })

            # Display Results
            df = pd.DataFrame(all_monthly_data)
            if not df.empty:
                print(df.to_string(index=False))
            else:
                print("No suitable OTM puts found.")

        except Exception as e:
            print(f"Error: {e}")

if __name__ == "__main__":
    get_monthly_otm_puts()
