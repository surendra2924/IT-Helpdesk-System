from flask import (
    Blueprint, render_template,
    request, g, redirect, url_for
)

knowledge = Blueprint("knowledge", __name__)

ARTICLES = [
    {
        "title": "Wi-Fi Not Connecting",
        "category": "Network",
        "description": "Unable to connect to a wireless network.",
        "steps": [
            "Check whether Wi-Fi is enabled.",
            "Ensure airplane mode is disabled.",
            "Confirm that the correct network is selected.",
            "Disconnect and reconnect to the network.",
            "Check whether other devices can connect.",
            "Contact IT support if the issue continues."
        ]
    },
    {
        "title": "VPN Connection Failed",
        "category": "Network",
        "description": "Unable to connect to the company VPN.",
        "steps": [
            "Verify that the internet connection is working.",
            "Confirm the approved VPN client is running.",
            "Check the VPN server address.",
            "Verify your login credentials without sharing them.",
            "Complete MFA if prompted.",
            "Record the error message and contact IT support."
        ]
    },
    {
        "title": "DNS Resolution Issue",
        "category": "Network",
        "description": "Unable to access websites using domain names.",
        "steps": [
            "Check whether the device is connected to the network.",
            "Verify whether multiple websites are affected.",
            "Use nslookup with an approved hostname to check DNS resolution.",
            "Record the returned error or result.",
            "Contact IT support before modifying company DNS settings."
        ]
    },
    {
        "title": "Printer Not Working",
        "category": "Hardware",
        "description": "Printer is offline or not responding.",
        "steps": [
            "Check whether the printer is powered on.",
            "Check the USB or network connection.",
            "Verify that paper and toner are available.",
            "Check whether the correct printer is selected.",
            "Inspect the print queue for errors.",
            "Escalate driver or hardware issues to IT support."
        ]
    },
    {
        "title": "Outlook Not Opening",
        "category": "Software",
        "description": "Unable to launch Outlook or access office emails.",
        "steps": [
            "Check the internet connection.",
            "Restart the Outlook application.",
            "Check for any displayed error messages.",
            "Verify whether approved webmail access is working.",
            "Contact IT support for profile or application repair."
        ]
    },
    {
        "title": "Computer Running Slowly",
        "category": "Software",
        "description": "Computer performance is slower than usual.",
        "steps": [
            "Check CPU and memory usage in Task Manager or Activity Monitor.",
            "Close unnecessary applications.",
            "Check available disk space.",
            "Save your work and restart the computer.",
            "Report persistent performance issues to IT support."
        ]
    },
    {
        "title": "Unable to Login",
        "category": "Account",
        "description": "Access denied or incorrect credentials.",
        "steps": [
            "Verify the username.",
            "Check whether Caps Lock is enabled.",
            "Complete MFA if required.",
            "Avoid repeated unsuccessful login attempts.",
            "Use the approved account recovery process.",
            "Contact IT support if the account is locked."
        ]
    },
    {
        "title": "Password Reset Request",
        "category": "Account",
        "description": "Forgotten or expired account password.",
        "steps": [
            "Open the organization's official password reset portal.",
            "Complete the required identity verification.",
            "Create a password according to company policy.",
            "Never share passwords or OTPs with anyone.",
            "Contact IT support if password recovery fails."
        ]
    }
]


@knowledge.route("/knowledge")
def knowledge_page():

    if not g.user:
        return redirect(url_for("login"))

    search = request.args.get("search", "").strip()
    category = request.args.get("category", "")

    categories = [
        "Network",
        "Hardware",
        "Software",
        "Account"
    ]

    articles = ARTICLES

    if category in categories:

        articles = [
            article
            for article in articles
            if article["category"] == category
        ]

    if search:

        keyword = search.lower()

        articles = [
            article
            for article in articles
            if keyword in (
                article["title"]
                + " "
                + article["description"]
                + " "
                + article["category"]
                + " "
                + " ".join(article["steps"])
            ).lower()
        ]

    return render_template(
        "knowledge.html",
        articles=articles,
        categories=categories,
        search=search,
        category=category
    )