from chatbot.data.coupons import COUPONS


def get_all_coupons() -> list[dict]:
    return [dict(c) for c in COUPONS]


def format_coupons() -> str:
    lines = ["🎉 Here are some available offers:", ""]
    for coupon in COUPONS:
        lines.append(coupon["code"])
        max_discount = coupon.get("max_discount")
        if coupon.get("code") == "FREEDEL" or not max_discount:
            lines.append(f"{coupon['description']}.")
        else:
            lines.append(f"{coupon['description']}, up to ₹{max_discount}")
        lines.append("")
    return "\n".join(lines).strip()
