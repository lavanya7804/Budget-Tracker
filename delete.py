import pymongo

# Connect to local MongoDB
client = pymongo.MongoClient("mongodb://localhost:27017/")
db = client["budget_db"]

# Drop entire collections (users + budgets)
db["users"].drop()
db["user_budgets"].drop()

print("✅ All data deleted from users and user_budgets collections.")
