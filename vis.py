import streamlit as st
import pymongo
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from datetime import datetime

# MongoDB connection
client = pymongo.MongoClient("mongodb://localhost:27017/")
db = client["budget_db"]
users_col = db["users"]
data_col = db["user_budgets"]

# Setup session state
if "username" not in st.session_state:
    st.session_state.username = None

# Title
st.title("💸 Personal Budget Tracker")

# Menu Logic
if st.session_state.username:
    menu = "Logged In"
else:
    menu = st.sidebar.selectbox("Choose Option", ["Login", "Sign Up"])

# --- SIGN UP ---
if menu == "Sign Up":
    st.subheader("📝 Create a New Account")
    new_user = st.text_input("Enter Username")
    new_pass = st.text_input("Enter Password", type="password")
    if st.button("Create Account"):
        if users_col.find_one({"username": new_user}):
            st.warning("❌ Username already exists!")
        else:
            users_col.insert_one({"username": new_user, "password": new_pass})
            st.success("✅ Account created successfully! Please Login.")

# --- LOGIN ---
elif menu == "Login":
    st.subheader("🔐 Login to Your Account")
    username = st.text_input("Username")
    password = st.text_input("Password", type="password")

    if st.button("Login"):
        user = users_col.find_one({"username": username, "password": password})
        if user:
            st.session_state.username = username
            st.rerun()
        else:
            st.error("❌ Invalid username or password.")

# --- LOGGED IN SECTION ---
elif menu == "Logged In":
    username = st.session_state.username
    st.success(f"Welcome, {username}! 🎉")

    if st.button("Logout"):
        st.session_state.username = None
        st.rerun()

    # --- INPUT FORM ---
    st.header("📅 Enter Your Monthly Budget")
    month = st.selectbox("Select Month", [
        "January", "February", "March", "April", "May", "June",
        "July", "August", "September", "October", "November", "December"
    ])
    year = st.number_input("Year", min_value=2000, max_value=2100, value=datetime.now().year)
    income = st.number_input("Income", min_value=0.0, step=100.0)

    st.markdown("### 🧾 Enter Your Expenses by Category")
    food = st.number_input("🍽️ Food", min_value=0.0, step=50.0)
    rent = st.number_input("🏠 Rent", min_value=0.0, step=50.0)
    transport = st.number_input("🚌 Transport", min_value=0.0, step=50.0)
    shopping = st.number_input("🛍️ Shopping", min_value=0.0, step=50.0)
    others = st.number_input("🧾 Other Expenses", min_value=0.0, step=50.0)
    savings = st.number_input("💰 Savings", min_value=0.0, step=50.0)

    total_expense = food + rent + transport + shopping + others

    if st.button("Save Budget"):
        data_col.update_one(
            {"username": username, "month": month, "year": year},
            {"$set": {
                "income": income,
                "food": food,
                "rent": rent,
                "transport": transport,
                "shopping": shopping,
                "others": others,
                "savings": savings,
                "expense": total_expense,
                "updated_at": datetime.now()
            }},
            upsert=True
        )
        st.success("📂 Data saved successfully!")
        st.rerun()

    # --- DISPLAY DATA ---
    st.header("📊 Budget Summary")
    records = list(data_col.find({"username": username}))
    if records:
        df = pd.DataFrame(records)
        df["savings_amount"] = df["savings"]
        df["remaining_balance"] = df["income"] - df["expense"] - df["savings"]
        df["month_year"] = df["month"] + " " + df["year"].astype(str)

        st.dataframe(df[["month_year", "income", "expense", "savings_amount", "remaining_balance"]].sort_values("month_year"))

        latest = df.sort_values("updated_at", ascending=False).iloc[0]
        categories = ["food", "rent", "transport", "shopping", "others"]
        values = [latest.get(cat, 0.0) for cat in categories]

        # Pie Chart - Expense Category Split
        st.subheader("🧹 Expense Category Split (Pie Chart)")
        fig1, ax1 = plt.subplots(figsize=(4, 4))
        ax1.pie(values, labels=categories, autopct='%1.1f%%', startangle=90, colors=sns.color_palette("pastel"))
        ax1.set_title("Expenses by Category")
        ax1.axis('equal')  # Equal aspect ratio ensures that pie is drawn as a circle.
        st.pyplot(fig1)
        st.markdown("🔎 *Where your money is going: food, rent, etc.*")


        # Horizontal Bar - Needs vs Wants
        st.subheader("🧠 Needs vs Wants (Bar)")
        needs = latest.get("food", 0.0) + latest.get("rent", 0.0) + latest.get("transport", 0.0)
        wants = latest.get("shopping", 0.0) + latest.get("others", 0.0)
        fig3, ax3 = plt.subplots(figsize=(4, 2.5))
        ax3.barh(["Needs", "Wants"], [needs, wants], color=["#4285F4", "#EA4335"])
        ax3.set_xlabel("Amount")
        ax3.set_title("Needs vs Wants")
        st.pyplot(fig3)
        st.markdown("🧭 *Check if you're spending more on needs or wants.*")


        # Stacked Bar Chart - Remaining Balance Breakdown
        st.subheader("📌 Remaining Breakdown (Stacked Bar)")
        df_sorted = df.sort_values("month_year")
        fig4, ax4 = plt.subplots(figsize=(6, 3))
        ax4.bar(df_sorted["month_year"], df_sorted["expense"], label="Expenses", color="red")
        ax4.bar(df_sorted["month_year"], df_sorted["savings"], bottom=df_sorted["expense"], label="Savings", color="green")
        ax4.bar(df_sorted["month_year"], df_sorted["remaining_balance"], bottom=df_sorted["expense"] + df_sorted["savings"], label="Remaining", color="gray")
        ax4.legend()
        ax4.set_xticklabels(df_sorted["month_year"], rotation=45)
        st.pyplot(fig4)
        st.markdown("📌 *Shows how income splits over time.*")

        # Single Line Chart - Monthly Expense Trend
        st.subheader("📉 Monthly Trend: Expenses Only")
        fig5, ax5 = plt.subplots(figsize=(6, 3))
        sns.lineplot(data=df_sorted, x="month_year", y="expense", marker="o", label="Expense", color="red", ax=ax5)
        ax5.set_xticklabels(ax5.get_xticklabels(), rotation=45)
        ax5.set_ylabel("Amount")
        ax5.set_title("Monthly Expenses Over Time")
        st.pyplot(fig5)
        st.markdown("📉 *Visualize how your expenses change month by month.*")
# Bar Chart - Savings by Month
        st.subheader("💰 Savings by Month")
        fig6, ax6 = plt.subplots(figsize=(6, 3))
        ax6.bar(df_sorted["month_year"], df_sorted["savings"], color="green")
        ax6.set_xlabel("Month")
        ax6.set_ylabel("Savings")
        ax6.set_title("Savings Over Time")
        ax6.set_xticklabels(df_sorted["month_year"], rotation=45)
        st.pyplot(fig6)
        st.markdown("📊 *Shows how much you saved each month.*")



        st.markdown("---")
        st.markdown("✅ *Visuals make finance simple and clear!*")
    else:
        st.info("No data found. Start by entering budget info.")