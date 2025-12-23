import json
from StarVellAPI.account import Account


def main():
    session_id = input("session_id: ").strip()
    acc = Account(session_id=session_id)

    prof = acc.get_profile() or {}
    user = prof.get("user") or {}

    print("\n=== SESSION CHECK ===")
    print("user_id:", user.get("id"))
    print("username:", user.get("username"))
    print("email:", user.get("email"))
    print("roles:", user.get("roles"))

    print("\n=== RAW USER ===")
    print(json.dumps(user, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
