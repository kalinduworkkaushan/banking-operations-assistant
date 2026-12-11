import pandas as pd
from pathlib import Path

examples = {
    "Card issue": [
        "My debit card is not working at the ATM.",
        "I need to replace my damaged bank card.",
        "My credit card was declined at a shop.",
        "The ATM retained my debit card.",
        "I cannot withdraw cash using my card.",
        "My new debit card has not arrived.",
        "I want to report my lost bank card.",
        "My card is blocked and I cannot make purchases.",
        "The chip on my card is not being recognised.",
        "I need help resetting my card PIN.",
        "My contactless card payment is failing.",
        "The ATM did not dispense cash after accepting my card.",
        "My debit card expired and I need a replacement.",
        "I cannot use my card for online purchases.",
        "My card keeps getting declined despite having funds.",
        "I received an error when activating my new card.",
        "I want to know the status of my replacement card.",
        "The cash machine swallowed my card.",
        "My card payment terminal says transaction declined.",
        "I need assistance with my ATM withdrawal limit."
    ],
    "Account access": [
        "I forgot my online banking password.",
        "My internet banking account is locked.",
        "I cannot log into the mobile banking application.",
        "The OTP is not arriving on my phone.",
        "I cannot access my online banking account.",
        "My login credentials are not being accepted.",
        "How can I reset my banking password?",
        "The application keeps signing me out.",
        "I am unable to complete the login verification.",
        "My account access was temporarily suspended.",
        "I changed my phone number and cannot receive login codes.",
        "The sign in page keeps showing an error.",
        "I cannot authenticate my internet banking session.",
        "My mobile banking app says invalid password.",
        "I need help recovering my online banking username.",
        "The one time password has expired before I received it.",
        "I am locked out after several failed login attempts.",
        "My banking application will not let me sign in.",
        "I cannot complete two factor authentication.",
        "Please help me restore access to digital banking."
    ],
    "Payment or transfer": [
        "My bank transfer has not reached the beneficiary.",
        "A scheduled payment was not processed.",
        "I need help making an international remittance.",
        "My standing order was not executed.",
        "The money transfer is still pending.",
        "I sent money to the wrong beneficiary.",
        "My bill payment failed yesterday.",
        "The recipient has not received my transfer.",
        "I need to check the status of a bank transfer.",
        "My scheduled utility payment was missed.",
        "A transaction is pending longer than expected.",
        "I want to cancel a transfer that has not completed.",
        "The payment confirmation does not appear.",
        "My beneficiary registration is not working.",
        "I was charged but the payment was unsuccessful.",
        "My salary transfer has not appeared in the account.",
        "How do I set up a recurring payment?",
        "The bank transfer reference is not showing.",
        "I need assistance with an overseas payment.",
        "My standing instruction appears to have failed."
    ],
    "Fraud concern": [
        "I noticed an unauthorized transaction on my account.",
        "Someone appears to have stolen my banking details.",
        "I received a suspicious message asking for my OTP.",
        "I think I am being targeted by a banking scam.",
        "There is an unknown card transaction I did not make.",
        "I clicked a phishing link claiming to be from my bank.",
        "Someone may have accessed my account without permission.",
        "I want to report a suspected fraudulent transfer.",
        "My card details may have been compromised.",
        "I received a suspicious call requesting my PIN.",
        "I did not authorize this withdrawal.",
        "I think someone is impersonating a bank employee.",
        "There is an unfamiliar payment on my statement.",
        "I received a fake banking website link.",
        "My account may be involved in an identity theft attempt.",
        "I suspect a scam involving a money transfer.",
        "Someone used my card without my knowledge.",
        "I want to report a possible account takeover.",
        "I received an email asking me to reveal my password.",
        "My banking information may have been exposed."
    ],
    "Account information": [
        "I need a copy of my latest bank statement.",
        "What is the current interest rate on my savings account?",
        "Please explain the monthly account maintenance fee.",
        "How can I check my account balance?",
        "I need information about my account charges.",
        "Where can I download my transaction statement?",
        "Please explain the minimum balance requirement.",
        "I want to know the interest earned on my savings.",
        "How do I obtain my account details?",
        "I need a statement for the previous month.",
        "What fees apply to my current account?",
        "Please clarify the service charge on my account.",
        "I want to understand the balance shown in my account.",
        "How can I request an account confirmation letter?",
        "I need details about my savings account benefits.",
        "Please provide information about bank transfer fees.",
        "I want to know my account opening date.",
        "Where can I view my monthly account summary?",
        "How do I obtain a bank balance confirmation?",
        "Please explain the charges listed on my statement."
    ],
    "Other / review": [
        "I would like to submit a general complaint.",
        "Can someone explain how the branch queue system works?",
        "I want to provide feedback about the service.",
        "Please tell me the location of your nearest branch.",
        "I need information about your banking services.",
        "How can I update my contact information at a branch?",
        "I would like to speak with a customer service representative.",
        "I have a question that does not fit the listed categories.",
        "Please explain the process for opening a new account.",
        "I want to make an appointment with a bank officer.",
        "The banking website is displaying an unusual error.",
        "I need assistance with a general banking enquiry.",
        "Please direct my complaint to the appropriate department.",
        "I would like to know your branch opening hours.",
        "I need help understanding a banking procedure.",
        "Can you provide information about your services?",
        "I want to report a problem with the bank website.",
        "Please arrange for a representative to contact me.",
        "I have a question about your customer service process.",
        "I need help with an enquiry not covered by the available options."
    ]
}

rows = []
counter = 1

for category, requests in examples.items():
    for request in requests:
        rows.append({
            "request_id": f"TRAIN-{counter:04d}",
            "request_text": request,
            "category": category
        })
        counter += 1

df = pd.DataFrame(rows)
output = Path("data/training_requests.csv")
df.to_csv(output, index=False, encoding="utf-8")

print("Dataset created:", output)
print("Total examples:", len(df))
print("\nExamples per category:")
print(df["category"].value_counts().to_string())
print("\nMissing values:")
print(df.isnull().sum().to_string())
print("\nDuplicate request texts:", df["request_text"].duplicated().sum())
