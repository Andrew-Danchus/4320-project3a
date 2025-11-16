# stock data visualizer
# gets stock info from alphavantage and shows chart in browser

import requests
import pandas as pd
import pygal
from datetime import datetime
from pygal.style import Style
from flask import Flask, render_template, request

# API key and base URL
API_KEY = "V9D15M17SJBWJQGE"
BASE_URL = "https://www.alphavantage.co/query"

def fetch_stock_data(symbol, function):
    params = {
        "function": function,
        "symbol": symbol,
        "apikey": API_KEY,
        "outputsize": "full"
    }
    if function == "TIME_SERIES_INTRADAY":
        params["interval"] = "30min"

    response = requests.get(BASE_URL, params=params)
    data = response.json()

    time_key = None
    for key in data.keys():
        if "Time Series" in key:
            time_key = key
            break

    if not time_key:
        print("API error:")
        print(data)
        return None

    return data


def process_data(json_data, start_date, end_date):
    time_key = None
    for key in json_data.keys():
        if "Time Series" in key:
            time_key = key
            break

    if not time_key:
        return None

    df = pd.DataFrame.from_dict(json_data[time_key], orient="index")
    df.index = pd.to_datetime(df.index)
    df = df.rename(columns={
        "1. open": "Open",
        "2. high": "High",
        "3. low": "Low",
        "4. close": "Close",
        "5. volume": "Volume"
    })
    df = df.sort_index()

    start = datetime.strptime(start_date, "%Y-%m-%d")
    end = datetime.strptime(end_date, "%Y-%m-%d")
    df = df.loc[(df.index >= start) & (df.index <= end)]

    if df.empty:
        return None

    return df

def plot_chart(df, chart_type, symbol):
    dates = df.index.to_pydatetime().tolist()
    open_prices = df["Open"].astype(float).tolist()
    high_prices = df["High"].astype(float).tolist()
    low_prices = df["Low"].astype(float).tolist()
    close_prices = df["Close"].astype(float).tolist()

    custom_style = Style(colors=('#e74c3c', '#3498db', '#27ae60', '#f1c40f'))

    if chart_type == "line":
        chart = pygal.DateLine(x_label_rotation=45, show_minor_x_labels=True, style=custom_style)
        chart.title = f"{symbol} Open, High, Low, and Close Prices"
        chart.add("Open", list(zip(dates, open_prices)))
        chart.add("High", list(zip(dates, high_prices)))
        chart.add("Low", list(zip(dates, low_prices)))
        chart.add("Close", list(zip(dates, close_prices)))
    else:
        chart = pygal.Bar(x_label_rotation=45, show_minor_x_labels=True, style=custom_style)
        chart.title = f"{symbol} Open, High, Low, and Close Prices"
        str_dates = [d.strftime("%Y-%m-%d") for d in dates]
        chart.x_labels = str_dates
        chart.add("Open", open_prices)
        chart.add("High", high_prices)
        chart.add("Low", low_prices)
        chart.add("Close", close_prices)

    return chart

# flask setup
app = Flask(__name__)

# load CSV
csv_path = "stocks.csv"
stock_symbols = pd.read_csv(csv_path, header=None).iloc[:, 0].tolist()

@app.route("/", methods=["GET", "POST"])
def index():
    chart_svg = None
    error_message = None
    if request.method == "POST":
        symbol = request.form.get("symbol")
        chart_type = request.form.get("chart_type")
        function = request.form.get("time_series")
        start_date = request.form.get("start_date")
        end_date = request.form.get("end_date")
        # fetch data
        data = fetch_stock_data(symbol, function)
        if data is None:
            error_message = "API returned no data"
        else:
            df = process_data(data, start_date, end_date)
            if df is None:
                error_message = "No data available for selected date range"
            else:
                chart = plot_chart(df, chart_type, symbol)
                chart_svg = chart.render_data_uri()

    return render_template("index.html",
                           symbols=stock_symbols,
                           chart_svg=chart_svg,
                           error_message=error_message)


if __name__ == "__main__":
    app.run(debug=True)