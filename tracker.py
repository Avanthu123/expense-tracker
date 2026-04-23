import json
import pandas as pd

from PyQt6 import uic
from PyQt6.QtWidgets import *
from PyQt6.QtCore import QDate, Qt

from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure

MONTH_ABBRS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
               "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

class ScrollableCanvas(FigureCanvas):
    def wheelEvent(self, event):
        event.ignore()

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        uic.loadUi("main.ui", self)
        self.submitButton.clicked.connect(self.handle_add_expense)
        self.apply_home_filters()

        # Table column sizing
        self.expenseTable.horizontalHeader().setStretchLastSection(True)
        self.expenseTable.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.expenseTable.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.expenseTable.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.expenseTable.verticalHeader().setDefaultSectionSize(50)

        # Home page filters
        self.filterBox.currentTextChanged.connect(self.apply_home_filters)
        self.filterMonthBox.currentTextChanged.connect(self.apply_home_filters)

        # Date picker
        self.dateEdit.setCalendarPopup(True)
        self.dateEdit.setDate(QDate.currentDate())
        self.dateEdit.setDisplayFormat("dd MMM yyyy")

        # Insights Tab: make it scrollable 
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea { border: none; background: transparent; }")

        insightsContainer = QWidget()
        insightsContainer.setStyleSheet("background: transparent;")
        self.insightsLayout = QVBoxLayout(insightsContainer)
        self.insightsLayout.setSpacing(20)
        self.insightsLayout.setContentsMargins(16, 16, 16, 16)

        scroll.setWidget(insightsContainer)
        self.verticalLayout.addWidget(scroll)


        # Insights header
        self.chartTitle = QLabel("Spending Insights")
        self.chartTitle.setStyleSheet("""
            font: bold 24pt "Futura";
            color: #2d2452;
            padding: 10px;
        """)
        self.insightsLayout.addWidget(self.chartTitle)

        # Insights month filter 
        filterRow = QHBoxLayout()
        filterLabel = QLabel("Filter by Month:")
        filterLabel.setStyleSheet("font: 22pt 'Futura'; color: #3a2e5c; padding: 10px;")
        filterRow.addWidget(filterLabel)
        filterRow.addWidget(self.filterMonthBox2)
        filterRow.addStretch()
        self.insightsLayout.addLayout(filterRow)

        self.filterMonthBox2.currentTextChanged.connect(self.refresh_insights)

        # Top category label
        self.topCategoryLabel = QLabel()
        self.topCategoryLabel.setStyleSheet("""
            font: 22pt "Futura";
            color: #3a2e5c;
            padding: 10px;
        """)
        self.insightsLayout.addWidget(self.topCategoryLabel)

        # PIE CHART
        self.figure = Figure(figsize=(5, 4))
        self.figure.set_facecolor("none")
        self.canvas = ScrollableCanvas(self.figure)
        self.canvas.setStyleSheet("""
            border: 1.5px solid black;
            border-radius: 10px;
            background: transparent;
        """)
        self.canvas.setMinimumHeight(450)
        self.insightsLayout.addWidget(self.canvas)

        # MONTHLY TREND CHART
        trendLabel = QLabel("Monthly Spending Trend")
        trendLabel.setStyleSheet("""
            font: bold 22pt "Futura";
            color: #2d2452;
            padding: 6px 0px 0px 0px;
        """)
        self.insightsLayout.addWidget(trendLabel)

        self.trendFigure = Figure(figsize=(5, 3))
        self.trendFigure.set_facecolor("none")
        self.trendCanvas = ScrollableCanvas(self.trendFigure)
        self.trendCanvas.setStyleSheet("""
            border: 1.5px solid #b0a8d9;
            border-radius: 10px;
            background: transparent;
        """)
        self.trendCanvas.setMinimumHeight(400)
        self.insightsLayout.addWidget(self.trendCanvas)

        # CATEGORY BAR CHART 
        catBarLabel = QLabel("Category Comparison")
        catBarLabel.setStyleSheet("""
            font: bold 22pt "Futura";
            color: #2d2452;
            padding: 6px 0px 0px 0px;
        """)
        self.insightsLayout.addWidget(catBarLabel)

        self.catBarFigure = Figure(figsize=(5, 3))
        self.catBarFigure.set_facecolor("none")
        self.catBarCanvas = ScrollableCanvas(self.catBarFigure)
        self.catBarCanvas.setStyleSheet("""
            border: 1.5px solid black;
            border-radius: 10px;
            background: transparent;
        """)
        self.catBarCanvas.setMinimumHeight(400)
        self.insightsLayout.addWidget(self.catBarCanvas)

        self.insightsLayout.addStretch()
        self.filterMonthBox2.view().setStyleSheet("background-color: white; color: #3a2e5c; width: 100px;")

        self.plot_category_chart()
        self.plot_monthly_trend()
        self.plot_category_bar()

    #  HOME PAGE FILTERING                                                 

    def apply_home_filters(self):
        category_filter = self.filterBox.currentText()
        month_filter = self.filterMonthBox.currentText()

        expenses = loadExpenses()

        if month_filter != "All months":
            expenses = [e for e in expenses 
                        if pd.to_datetime(e["date"]).strftime("%b") == month_filter]

        if category_filter != "All categories":
            expenses = [e for e in expenses if e["category"] == category_filter]

        self.expenseTable.setRowCount(len(expenses))
        self.populate_table(expenses)

        self.refresh_home_stat_label(expenses, category_filter)

    def refresh_home_stat_label(self, filtered_expenses, category_filter):
        if not filtered_expenses:
            self.highestSpend.setText("No data for this selection")
            return

        if category_filter == "All categories":
            cat_totals = {}
            for e in filtered_expenses:
                cat = e["category"]
                cat_totals[cat] = cat_totals.get(cat, 0) + float(e["amount"])
            
            max_cat = max(cat_totals, key=cat_totals.get)
            self.highestSpend.setText(
                f"Highest Category: {max_cat} (₹{cat_totals[max_cat]:,.2f})"
            )
        else:
            total = sum(float(e["amount"]) for e in filtered_expenses)
            self.highestSpend.setText(
                f"Total {category_filter} Spend: ₹{total:,.2f}"
            )

    #  INSIGHTS FILTERING                                                  

    def get_filtered_expenses_for_insights(self):
        expenses = loadExpenses()
        month = self.filterMonthBox2.currentText()
        if month != "All months":
            expenses = [e for e in expenses
                        if pd.to_datetime(e["date"]).strftime("%b") == month]
        return expenses

    def refresh_insights(self):
        self.plot_category_chart()
        self.plot_monthly_trend()
        self.plot_category_bar()

    #  ADD / EDIT EXPENSE                                                  

    def handle_add_expense(self):
        date = self.dateEdit.date().toString("yyyy-MM-dd")
        category = self.categoryBox.currentText()
        amount = self.amountInput.text().strip()
        notes = self.notesInput.text()

        if not amount:
            return

        try:
            amount_val = float(amount)
        except ValueError:
            QMessageBox.warning(self, "Invalid Amount", "Please enter a valid number for amount.")
            return

        expense = {
            "date": date,
            "category": category,
            "amount": amount_val,
            "notes": notes,
        }

        if hasattr(self, "current_edit_id"):
            expenses = loadExpenses()
            for e in expenses:
                if e["id"] == self.current_edit_id:
                    e["date"] = date
                    e["category"] = category
                    e["amount"] = amount_val
                    e["notes"] = notes
            saveExpenses(expenses)
            del self.current_edit_id
        else:
            addExpense(expense)

        self.apply_home_filters()
        self.amountInput.clear()
        self.notesInput.clear()
        self.plot_category_chart()
        self.plot_monthly_trend()
        self.plot_category_bar()

    # TABLE

    def populate_table(self, expenses):
        for row, expense in enumerate(expenses):
            self.expenseTable.setItem(row, 0, QTableWidgetItem(str(expense["id"])))
            self.expenseTable.setItem(row, 1, QTableWidgetItem(expense["date"]))
            self.expenseTable.setItem(row, 2, QTableWidgetItem(expense["category"]))
            self.expenseTable.setItem(row, 3, QTableWidgetItem(f"₹{float(expense['amount']):,.2f}"))
            self.expenseTable.setItem(row, 4, QTableWidgetItem(expense["notes"]))

            delbtn = QPushButton("Delete")
            delbtn.setStyleSheet("""
                QPushButton {
                    background-color: #ffe0e0;
                    border: 1px solid #ffb3b3;
                    border-radius: 8px;
                    padding: 3px;
                    color: #5c2e2e;
                    font: 16pt "Futura";
                }
                QPushButton:hover { background-color: #ffcccc; }
                QPushButton:pressed { background-color: #ffb3b3; }
            """)

            editbtn = QPushButton("Edit")
            editbtn.setStyleSheet("""
                QPushButton {
                    background-color: #e0ffe8;
                    border: 1px solid #b3ffcc;
                    border-radius: 8px;
                    padding: 3px;
                    color: #2e5c3a;
                    font: 16pt "Futura";
                }
                QPushButton:hover { background-color: #ccffd9; }
                QPushButton:pressed { background-color: #b3ffcc; }
            """)

            editbtn.setMinimumWidth(60)
            delbtn.setMinimumWidth(60)
            editbtn.setMinimumHeight(20)
            delbtn.setMinimumHeight(20)

            container = QWidget()
            container.setStyleSheet("background: transparent; border: none;")
            layout = QHBoxLayout(container)
            layout.addWidget(editbtn)
            layout.addWidget(delbtn)
            layout.setSpacing(2)
            layout.setContentsMargins(1, 1, 1, 1)

            self.expenseTable.setCellWidget(row, 5, container)
            delbtn.clicked.connect(lambda _, id=expense["id"]: self.delete_expense(id))
            editbtn.clicked.connect(lambda _, e=expense: self.load_into_form(e))

    def load_table(self):
        expenses = loadExpenses()
        self.expenseTable.setRowCount(len(expenses))
        self.populate_table(expenses)

    # STATS

    def update_highest_spend(self):
        expenses = loadExpenses()
        if not expenses:
            self.highestSpend.setText("No data")
            return

        category_totals = {}
        for e in expenses:
            cat = e["category"]
            category_totals[cat] = category_totals.get(cat, 0) + float(e["amount"])

        max_category = max(category_totals, key=category_totals.get)
        self.highestSpend.setText(
            f"Highest Category: {max_category} (₹{category_totals[max_category]:,.2f})"
        )

    #  DELETE / EDIT                                                       

    def delete_expense(self, id):
        expenses = loadExpenses()
        expenses = [e for e in expenses if e["id"] != id]
        saveExpenses(expenses)
        self.apply_home_filters()
        self.plot_category_chart()
        self.plot_monthly_trend()
        self.plot_category_bar()

    def load_into_form(self, expense):
        self.current_edit_id = expense["id"]
        self.amountInput.setText(str(expense["amount"]))
        self.notesInput.setText(expense["notes"])
        self.categoryBox.setCurrentText(expense["category"])
        self.dateEdit.setDate(QDate.fromString(expense["date"], "yyyy-MM-dd"))

    #  CHARTS                                                              
    def plot_category_chart(self):
        expenses = self.get_filtered_expenses_for_insights()

        self.figure.clear()
        ax = self.figure.add_subplot(111)

        if not expenses:
            ax.text(0.5, 0.5, "No data for selected month",
                    ha="center", va="center", fontsize=12, color="#888")
            ax.axis("off")
            self.topCategoryLabel.setText("No data")
            self.canvas.draw()
            return

        category_totals = {}
        for e in expenses:
            category_totals[e["category"]] = category_totals.get(e["category"], 0) + float(e["amount"])

        grand_total = sum(category_totals.values())

        def make_autopct(values):
            def autopct(pct):
                val = pct * grand_total / 100.0
                return f"{pct:.1f}%\n₹{val:,.0f}"
            return autopct

        ax.pie(
            list(category_totals.values()),
            labels=list(category_totals.keys()),
            autopct=make_autopct(list(category_totals.values())),
            startangle=140,
            wedgeprops={"linewidth": 0.8, "edgecolor": "black"},
        )

        ax.set_title(f"Spending by Category  (Total: ₹{grand_total:,.2f})", fontsize=11, pad=14)

        max_category = max(category_totals, key=category_totals.get)
        self.topCategoryLabel.setText(
            f"Highest spending: {max_category}  —  ₹{category_totals[max_category]:,.2f}"
            f"  ({category_totals[max_category]/grand_total*100:.1f}% of total)"
        )

        self.figure.tight_layout()
        self.canvas.draw()
        self.canvas.mpl_connect("motion_notify_event", self.on_hover)

    def plot_monthly_trend(self):
        expenses = loadExpenses()

        self.trendFigure.clear()
        ax = self.trendFigure.add_subplot(111)
        ax.patch.set_facecolor('none')

        if not expenses:
            ax.text(0.5, 0.5, "No data available",
                    ha="center", va="center", fontsize=12, color="#888")
            ax.axis("off")
            self.trendCanvas.draw()
            return

        df = pd.DataFrame(expenses)
        df["date"] = pd.to_datetime(df["date"])
        df["month_key"] = df["date"].dt.to_period("M")
        monthly = df.groupby("month_key")["amount"].sum().sort_index()
        labels = [p.strftime("%b %Y") for p in monthly.index]

        bars = ax.bar(range(len(labels)), monthly.values, color="#a29bfe",
                      edgecolor="#7c6fd4", linewidth=0.8)

        # Annotate bars with exact ₹ values
        for bar, val in zip(bars, monthly.values):
            ax.text(bar.get_x() + bar.get_width() / 2,
                    bar.get_height() + max(monthly.values) * 0.02,
                    f"₹{val:,.0f}", ha="center", va="bottom", fontsize=12, color="#2d2452")

        ax.set_xticks(range(len(labels)))
        ax.set_xticklabels(labels, rotation=30, ha="right", fontsize=12)
        ax.set_ylabel("Total (₹)", fontsize=16)
        ax.set_title("Monthly Spending Trend", fontsize=11)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)

        self.trendFigure.tight_layout()
        self.trendCanvas.draw()

    def plot_category_bar(self):
        expenses = self.get_filtered_expenses_for_insights()

        self.catBarFigure.clear()
        ax = self.catBarFigure.add_subplot(111)
        ax.patch.set_facecolor('none')

        if not expenses:
            ax.text(0.5, 0.5, "No data for selected month",
                    ha="center", va="center", fontsize=12, color="#888")
            ax.axis("off")
            self.catBarCanvas.draw()
            return

        category_totals = {}
        for e in expenses:
            category_totals[e["category"]] = category_totals.get(e["category"], 0) + float(e["amount"])

        sorted_cats = sorted(category_totals.items(), key=lambda x: x[1])
        cats = [c[0] for c in sorted_cats]
        vals = [c[1] for c in sorted_cats]

        colors = ["#fd79a8", "#74b9ff", "#55efc4", "#fdcb6e",
                  "#a29bfe", "#e17055", "#00cec9", "#b2bec3"]
        bar_colors = [colors[i % len(colors)] for i in range(len(cats))]

        bars = ax.barh(cats, vals, color=bar_colors, edgecolor="black", linewidth=0.8)

        for bar, val in zip(bars, vals):
            ax.text(bar.get_width() + max(vals) * 0.01,
                    bar.get_y() + bar.get_height() / 2,
                    f"₹{val:,.0f}", va="center", fontsize=9, color="#2d2452")

        ax.set_xlabel("Total (₹)", fontsize=10)
        ax.set_title("Category Comparison", fontsize=11)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)

        self.catBarFigure.tight_layout()
        self.catBarCanvas.draw()

    def on_hover(self, event):
        if event.inaxes:
            for wedge in event.inaxes.patches:
                if wedge.contains_point([event.x, event.y]):
                    wedge.set_alpha(0.7)
                else:
                    wedge.set_alpha(1.0)
            self.canvas.draw_idle()


#  HELPERS                                                    
         
def addExpense(expenseDict):
    expenses = loadExpenses()
    new_id = max((e["id"] for e in expenses), default=0) + 1
    expenseDict["id"] = new_id
    expenses.append(expenseDict)
    saveExpenses(expenses)

def loadExpenses():
    try:
        with open("data.json", "r") as f:
            data = json.load(f)
            return data if isinstance(data, list) else []
    except (FileNotFoundError, json.JSONDecodeError):
        return []

def saveExpenses(expenseList):
    with open("data.json", "w") as f:
        json.dump(expenseList, f, indent=4)


app = QApplication([])
window = MainWindow()
window.show()
app.exec()