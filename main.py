import kivy
import requests
import pandas as pd
import numpy as np

from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.textinput import TextInput
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.gridlayout import GridLayout
import yfinance as yf
import pandas as pd
#from indicators import calculate_ma, calculate_hma, calculate_rsi
from kivy.uix.textinput import TextInput
from datetime import datetime

def on_focus(instance, value):
        if value:  # If focused
            instance.text = ""

class StockViewer(BoxLayout):
    def __init__(self, **kwargs):
        super().__init__(orientation='vertical', **kwargs)
        self.ticker_input = TextInput(hint_text='Enter NSE ticker (e.g. RELIANCE.NS)', size_hint_y=None, height=40)
        self.add_widget(self.ticker_input)
        self.fetch_btn = Button(text='Fetch Data', size_hint_y=None, height=40)
        self.fetch_btn.bind(on_press=self.fetch_data)
        self.add_widget(self.fetch_btn)
        self.scroll = ScrollView(size_hint=(1, 1))
        self.result_box = BoxLayout(orientation='vertical', size_hint_y=None)
        self.result_box.bind(minimum_height=self.result_box.setter('height'))
        self.scroll.add_widget(self.result_box)
        self.add_widget(self.scroll)
        self.ticker_input.bind(focus=on_focus)
        

        
        
        
    


    def get_ticker(company_name):
        url = "https://query2.finance.yahoo.com/v1/finance/search"
        headers = {"User-Agent": "Mozilla/5.0"}
        params = {"q": company_name, "quotes_count": 1, "country": "India"}
        response = requests.get(url, headers=headers, params=params)
        data = response.json()
        # Get the first symbol from returned search
        symbol = data['quotes']['symbol']
        return symbol

    def fetch_data(self, instance):
        combined_1d = ""
        combined_1wk = ""
        combined_1mo = ""
        
        base_ticker = self.ticker_input.text.strip()
        self.result_box.clear_widgets()

        if not base_ticker:
            self.result_box.add_widget(Label(text="Please enter a ticker."))
            return

        # Try NSE first
        ticker = base_ticker + ".NS"
        #ticker_symbol = get_ticker(ticker)
        ticker_obj = yf.Ticker(ticker)
        info = ticker_obj.info

        # If NSE has no valid data, try BSE
        if not info or 'longName' not in info or info['longName'] == "":
            ticker = base_ticker + ".BO"
            ticker_obj = yf.Ticker(ticker)
            info = ticker_obj.info
            
       
        # Continue with your logic...
        try:
            ticker_obj = yf.Ticker(ticker)
            info = ticker_obj.info
            name = info.get("longName", "N/A")
            self.result_box.add_widget(Label(text=f"[b]Stock Name:[/b] {name} - Symbol {ticker}", markup=True, size_hint_y=None, height=30))
            intervals = [
                ("15m", "15d"),
                ("30m", "30d"),
                ("60m", "60d"),
                ("1d", "1y"),
                ("1wk", "5y"),
                ("1mo", "10y")
            ]
            columns = ['Date','Low','High','Open','Close','Daydiff','Change','Buy@','Sell@','BuyPrice','SellPrice','Volume','Mode','Mean']
            for interval, period in intervals:
                if interval == "1wk":
                    data = ticker_obj.history(period="2mo", interval="1d")
                    if not data.empty:
                        data = data.resample('W').agg({
                            'Open': 'first',
                            'High': 'max',
                            'Low': 'min',
                            'Close': 'last',
                            'Volume': 'sum'
                        }).dropna()
                    else:
                        self.result_box.add_widget(Label(text=f"[b]Stock Name:[/b] {name}[b]{interval}[/b]: No data.", markup=True, size_hint_y=None, height=30))
                        continue
                elif interval == "1mo":
                    data = ticker_obj.history(period="1y", interval="1d")
                    if not data.empty:
                        data = data.resample('M').agg({
                            'Open': 'first',
                            'High': 'max',
                            'Low': 'min',
                            'Close': 'last',
                            'Volume': 'sum'
                        }).dropna()
                    else:
                        self.result_box.add_widget(Label(text=f"[b]{interval}[/b]: No data.", markup=True, size_hint_y=None, height=30))
                        continue
                else:
                    data = ticker_obj.history(period=period, interval=interval)
                # Check if data is empty or does not contain 'Close' column
                if 'Close' not in data.columns or data.empty:
                    self.result_box.add_widget(Label(text=f"[b]Stock Name:[/b] {name}[b]{interval}[/b]: No data.", markup=True, size_hint_y=None, height=30))
                    continue
                #data['MA216'] = round(calculate_ma(data['Close'], 216),2)
                #data['MA54'] = round(calculate_ma(data['Low'], 54),2)
                #data['HMA54'] = round(calculate_hma(data['Low'], 54),2)
                #data['RSI14'] = round(calculate_rsi(data['Close'], 14),2)
                data['Sell@'] = round((data['High']-data['Close']),2)
                data['Buy@'] = round((data['Open']-data['Low']),2)
                data['Daydiff'] = round((data['Close']-data['Open']),2)
                data['LH_Change'] = round((data['High']-data['Low']),2)
                data['PrevClose'] = data['Close'].shift(1)
                data['OC_Change'] = data['Close'] - data['PrevClose']
                data['Change'] = round((data['LH_Change']-data['OC_Change']),2)
                #data['BuyPrice'] = data['Open'] - data['Buy@'].shift(1)
                if( data['Daydiff'].shift(1) is None):
                    data['BuyPrice'] = round(data['Open'] - data['Buy@'].shift(1),2)
                else:
                    data['BuyPrice'] = round(data['Open'] - (abs(data['Change'].shift(1))/3),2)
                if( data['Change'].shift(1) is None):
                    data['SellPrice'] = round(data['Open'] + data['Sell@'].shift(1),2)
                else:
                    data['SellPrice'] = round(data['Open'] + 2*(abs(data['Change'].shift(1))/3),2)
                data['Mean'] = round(data['Close'].rolling(window=9).mean(),2)
                
                def rolling_mode(series):
                    mode_vals = series.mode()
                    return mode_vals.iloc[0] if not mode_vals.empty else np.nan


                data['Mode'] = data['Close'].rolling(window=9).apply(rolling_mode).round(2)

                # moving average of the 'Close' values over the previous 20 rows
                last = data.tail(1)
                self.result_box.add_widget(Label(text=f"[b]Stock Name:[/b] {name}[b]{interval}[/b]:", markup=True, size_hint_y=None, height=30))
               # Table header
                table = GridLayout(cols=len(columns), size_hint_y=None, height=30)
                for col in columns:
                    table.add_widget(Label(text=f"[b]{col}[/b]", markup=True))
                self.result_box.add_widget(table)

                # Display last 5 rows
                last_rows = data.tail(9)
                for _, row in last_rows.iterrows():
                    table_row = GridLayout(cols=len(columns), size_hint_y=None, height=30)
                     # Add date first
                    #date_str = row.name.strftime('%d-%m %H:%M')  # Format as needed
                    date_str = row.name.strftime('%d-%m-%y')  # Format as needed
                    table_row.add_widget(Label(text=date_str))
                    # Add other columns
                    for col in columns[1:]:  # Skip 'Date' since it's already added
                        val = row[col]
                        if (col == 'Daydiff' and val < 0) and (row['Buy@'] < row['Sell@']):
                            table_row.add_widget(Label(text=f"[color=ff0000]{round(val, 2)}[/color]", markup=True))
                        elif (col == 'Daydiff' and val > 0) and (row['Buy@'] > row['Sell@']):
                            table_row.add_widget(Label(text=f"[b][color=00ff00]{round(val, 2)}[/color][/b]", markup=True))
                        elif (col == 'Daydiff' and val < 0) and (row['Buy@'] > row['Sell@']):
                            table_row.add_widget(Label(text=f"[b]<[color=00ff00]{round(val, 2)}[/color]>[/b]", markup=True))    
                        elif col == 'Sell@' and (row['Daydiff'] < 0) and (row['Buy@'] < row['Sell@']):
                        # Highlight Sell@ in red if Daydiff is negative
                            table_row.add_widget(Label(text=f"[color=ff0000]{round(val, 2)}[/color]", markup=True))
                        elif col == 'Buy@' and (row['Daydiff'] > 0) and (row['Buy@'] > row['Sell@']):
                        # Highlight Sell@ in red if Daydiff is negative
                            table_row.add_widget(Label(text=f"[b][color=00ff00]{round(val, 2)}[/color][/b]", markup=True))
                        elif col == 'Buy@' and (val <= 0.9) or col == 'Sell@' and (val <= 0.9):
                        # Highlight Buy @Sell@ in Blue if Either Buy@ or Sell@ is zero
                            table_row.add_widget(Label(text=f"[b][color=0000ff]{round(val, 2)}[/color][/b]", markup=True))    
                            if col == 'Daydiff' and val > 0:
                                table_row.add_widget(Label(text=f"[b][color=00ff00]{round(val, 2)}[/color][/b]", markup=True))
                        else:
                            table_row.add_widget(Label(text=str(round(val, 2)), markup=True))
                    self.result_box.add_widget(table_row)


                # Signals
                self.result_box.add_widget(Label(text=self.display_signals(data), markup=True, size_hint_y=None, height=40))
                # Calculate standard deviation for selected columns
                sd_values = last_rows[['Low','High','Open','Close','Buy@','Sell@','Mean','Volume']].std()
                # Display SD values
                sd_table = GridLayout(cols=2, size_hint_y=None, height=30 * len(sd_values))
                sd_table.add_widget(Label(text="[b]Column[/b]", markup=True))
                sd_table.add_widget(Label(text="[b]SD[/b]", markup=True))

                buy_sd = sd_values['Buy@']
                sell_sd = sd_values['Sell@']

                # Add SD values to the table
                for col, sd in sd_values.items():
                    sd_table.add_widget(Label(text=col, markup=True))  # Column name
                    # Display SD with color coding
                    if col == 'Buy@':
                        sd_table.add_widget(Label(text=f"[color=ff0000]{round(sd, 2)}[/color]", markup=True))
                    elif col == 'Sell@':
                        sd_table.add_widget(Label(text=f"[color=00ff00]{round(sd, 2)}[/color]", markup=True))
                    else:
                        sd_table.add_widget(Label(text=str(round(sd, 2)), markup=True))
               
               
                # Add SD table to result box
                self.result_box.add_widget(Label(text="[b]Standard Deviation of Last 5 Rows[/b]", markup=True, size_hint_y=None, height=30))
                self.result_box.add_widget(sd_table)
                '''
                
                if buy_sd > sell_sd:
                    self.result_box.add_widget(Label(text="[b][color=00ff00]Buy SD is greater than Sell SD - Buyers are STRONG - { i.e Buy@ LOW Price & SELL HIGH }[/b]  ", markup=True, size_hint_y=None, height=30))
                else:
                    self.result_box.add_widget(Label(text="[b][color=ff0000]Sell SD is greater than or Buy SD - Sellers are STRONG - { JUST SELL at STOP LOSS / EXIT }[/b]  ", markup=True, size_hint_y=None, height=30))
                 '''  
                    
                # Calculate mean and standard deviation of last 5 closing prices
                prices = last_rows['Close']
                mean = prices.mean()
                sd = prices.std()
                latest_price = prices.iloc[-1]

                # Generate signal based on breakout/breakdown logic
                if latest_price > mean + sd:
                    signal_text = "[b][color=00ff00]Consider trading (possible breakout)[/color][/b]"
                elif latest_price < mean - sd:
                    signal_text = "[b][color=ff0000]Consider shorting (possible breakdown)[/color][/b]"
                else:
                    signal_text = "[b]Hold/Wait (no clear signal)[/b]"

                # Display the signal
                self.result_box.add_widget(Label(text=signal_text, markup=True, size_hint_y=None, height=30))
             
                self.breakout_table_data = []
                if interval in ['1d', '1wk', '1mo']:
                    prices = last_rows['Close']
                    mean = prices.mean()
                    sd = prices.std()
                    latest_price = prices.iloc[-1]

                    if latest_price > mean + sd:
                        signal = "Breakout"
                        color = "00ff00"
                    elif latest_price < mean - sd:
                        signal = "Breakdown"
                        color = "ff0000"
                    else:
                        signal = "Hold"
                        color = "ffffff"

                    self.breakout_table_data.append((interval, round(latest_price, 2), round(mean, 2), round(sd, 2), signal, color))                    
     
                        # Display breakout/breakdown summary table
                    if self.breakout_table_data:
                        self.result_box.add_widget(Label(text="[b]Breakout/Breakdown Summary[/b]", markup=True, size_hint_y=None, height=30))
                        summary_table = GridLayout(cols=5, size_hint_y=None, height=30 * (len(self.breakout_table_data) + 1))
                        
                        
                        # Create a tab-separated text string from your data
                        stock_name = name
                        current_date = datetime.now().strftime('%d-%m-%Y')
                       
                        # Prepare your table text with date
                        
                        for interval, price, mean, sd, signal, color in self.breakout_table_data:
                            # Build header conditionally
                            if interval in ['1wk', '1mo']:
                                # No stock name and date for weekly and monthly intervals
                                header = "Interval\tLatest Price\tMean\tSD\tSignal\n"
                            else:
                                # Include stock name and date for other intervals
                                header = f"Stock: {name} - Symbol: {ticker} \nDate: {current_date}\n\nInterval\tLatest Price\tMean\tSD\tSignal\n"
                            rows = ""
                            rows += f"{interval}\t{price}\t{mean}\t{sd}\t{signal}\n"
                            

                            table_text = header + rows

                            # Create or reuse a TextInput widget to show the text
                            text_widget = TextInput(text=table_text, multiline=True, readonly=True,  size_hint_y=None)
                            # Adjust height based on number of lines
                            text_widget.height = 30 * (len(self.breakout_table_data) + 3)
                            text_widget.size_hint_x = 1

                            # Add the TextInput widget to the result box instead of GridLayout table
                            self.result_box.add_widget(text_widget)
                            
                           
                            # ALL together
                            combined_text = ""
                            S_header= f"Stock: {name} - Symbol: {ticker} \nDate: {current_date}\n"
                            combined_text += S_header
                            # Add a single header for the table
                            #header = f"\nInterval:\tLatest Price\tMean\tSD\tSignal\n"
                            #combined_text += header
                           
                          
                            
                                  
                                # ... your breakout calculation code ...
                                # Format the header and rows for this interval
                            if interval in ['1d']:
                                    header = f"\nInterval:\tLatest Price\tMean\tSD\tSignal\n"
                                    rows = f"{interval}\t{price}\t{mean}\t{sd}\t{signal}\n"
                                    combined_1d =  header + rows
                            elif interval in ['1wk'] :
                                    header = f"\nInterval:\tLatest Price\tMean\tSD\tSignal\n"
                                    rows = f"{interval}\t{price}\t{mean}\t{sd}\t{signal}\n"
                                    combined_1wk = header + rows 
                            elif interval in ['1mo'] :
                                    header = f"\nInterval:\tLatest Price\tMean\tSD\tSignal\n"
                                    rows = f"{interval}\t{price}\t{mean}\t{sd}\t{signal}\n"
                                    combined_1mo =  header + rows
                            else:
                                    continue    
                            combined_text = S_header + combined_1d + combined_1wk + combined_1mo    

                               
                                

                            # Finally, display all intervals in one widget
                            text_widget = TextInput(text=combined_text, multiline=True, readonly=True, size_hint_y=None)
                            text_widget.height = 50 * (combined_text.count('\n') + 5)
                            self.result_box.add_widget(text_widget)

                        
        except Exception as e:
            self.result_box.add_widget(Label(text=f"Error: {e}"))
            
            

    def display_signals(self, data):
        output = ""
        # Displaying signals based on the last row of data
        daydiff = data['Daydiff'].iloc[-1]
        if (daydiff < 0) and (data['Buy@'].iloc[-1] < data['Sell@'].iloc[-1]):
            output += f"[color=00ff00] INTRADAY - TIP :MARKET WILL FALL  BUY at LOW  - BUY @ <= {data['Open'].iloc[-1]-data['Buy@'].iloc[-1]:.2f} /  LOW ~ {data['Open'].iloc[-1]-data['Sell@'].iloc[-1]:.2f} , HIGH ~ {data['Open'].iloc[-1]+data['Buy@'].iloc[-1]:.2f}[/color]\n"
        else:
            output += f"[color=ff0000]INTRADAY - TIP: MARKET WILL 'GROW GREEN CANDLE' - SELL and MAKE PROFIT  SELL @ >= {data['Open'].iloc[-1]+data['Sell@'].iloc[-1]:.2f} /  HIGH ~ {data['Open'].iloc[-1]+data['Buy@'].iloc[-1]:.2f} , LOW ~ {data['Open'].iloc[-1]-data['Sell@'].iloc[-1]:.2f}[/color]\n"
      
        
        
        return output
    
    




class StockApp(App):
    def build(self):
        return StockViewer()

if __name__ == '__main__':
    StockApp().run()
