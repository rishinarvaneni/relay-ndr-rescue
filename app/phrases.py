"""Reviewed reply templates in English, Roman Hindi, Hindi and Tamil."""

LANGS = ["en", "hinglish", "hi", "ta"]
messages = {
    "hello": [
        "Hi {name}! I’m Relay, your delivery assistant for {brand}.",
        "Hi {name}! Main {brand} ka delivery assistant Relay hoon.",
        "नमस्ते {name}! मैं {brand} का डिलीवरी सहायक Relay हूँ।",
        "வணக்கம் {name}! நான் {brand} டெலிவரி உதவியாளர் Relay.",
    ],
    "CUSTOMER_NOT_REACHABLE": [
        "We couldn’t reach you for your delivery. When would you like us to try again?",
        "Delivery ke waqt aapse baat nahi hui. Dobara kab aayein?",
        "डिलीवरी के समय आपसे संपर्क नहीं हुआ। दोबारा कब आएँ?",
        "டெலிவரியின்போது உங்களைத் தொடர்புகொள்ள முடியவில்லை. மீண்டும் எப்போது வரலாம்?",
    ],
    "ADDRESS_ISSUE": [
        "We couldn’t locate your address. Please share your house number, street, nearby landmark and 6-digit PIN.",
        "Address nahi mila. House number, street, landmark aur 6 digit PIN bhejiye.",
        "पता नहीं मिला। मकान नंबर, गली, पास की निशानी और 6 अंकों का पिन भेजें।",
        "முகவரி கிடைக்கவில்லை. வீட்டு எண், தெரு, அருகிலுள்ள அடையாளம் மற்றும் 6 இலக்க அஞ்சல் குறியீட்டை அனுப்பவும்.",
    ],
    "COD_NOT_READY": [
        "Cash wasn’t available at delivery. Would you like to pay online via a secure link or pick another delivery slot?",
        "Cash nahi tha. Online payment link chahiye ya delivery ka naya time?",
        "डिलीवरी के समय नकद नहीं था। ऑनलाइन भुगतान का लिंक चाहिए या दोबारा डिलीवरी का समय चुनेंगे?",
        "பணம் தயாராக இல்லை. ஆன்லைன் கட்டண இணைப்பு வேண்டுமா அல்லது வேறு நேரத்தில் டெலிவரி வேண்டுமா?",
    ],
    "CUSTOMER_REFUSED": [
        "Your order was marked refused. Would you like another attempt or should we return it to the seller?",
        "Order refuse hua tha. Dobara delivery karein ya wapas bhejein?",
        "ऑर्डर अस्वीकार हुआ था। दोबारा डिलीवरी करें या वापस भेजें?",
        "ஆர்டர் மறுக்கப்பட்டது. மீண்டும் அனுப்பவா அல்லது விற்பனையாளரிடம் திருப்பி அனுப்பவா?",
    ],
    "FUTURE_DELIVERY_REQUESTED": [
        "You asked for a later delivery. Which day and time slot works for you?",
        "Aapne baad mein delivery maangi thi. Kaunsa din aur time theek hai?",
        "आपने बाद में डिलीवरी माँगी थी। कौन सा दिन और समय ठीक रहेगा?",
        "பின்னர் டெலிவரி கேட்டிருந்தீர்கள். எந்த நாள், நேரம் வசதியாக இருக்கும்?",
    ],
    "askday": [
        "Which day works? Choose today or the next 3 days, excluding Sundays.",
        "Aaj ya agle 3 din mein kaunsa din? Sunday band hai.",
        "आज या अगले 3 दिनों में कौन सा दिन? रविवार को सेवा बंद है।",
        "இன்று அல்லது அடுத்த 3 நாட்களில் எந்த நாள்? ஞாயிறு விடுமுறை.",
    ],
    "askslot": [
        "Which slot works best — morning, afternoon or evening?",
        "Subah, dopahar ya shaam?",
        "सुबह, दोपहर या शाम?",
        "காலை, மதியம் அல்லது மாலை?",
    ],
    "invalid": [
        "That date isn’t available. Choose today or the next 3 days, except Sunday.",
        "Yeh date available nahi hai. Aaj ya agle 3 din mein Sunday chhod kar batayein.",
        "यह दिन उपलब्ध नहीं है। रविवार छोड़कर आज या अगले 3 दिनों में चुनें।",
        "அந்த நாள் கிடைக்கவில்லை. ஞாயிறு தவிர இன்று அல்லது அடுத்த 3 நாட்களில் தேர்வு செய்யவும்.",
    ],
    "morning": ["morning", "subah", "सुबह", "காலை"],
    "afternoon": ["afternoon", "dopahar", "दोपहर", "மதியம்"],
    "evening": ["evening", "shaam", "शाम", "மாலை"],
    "reattempt": [
        "Shall I reschedule your delivery for {details}? Reply Yes to confirm.",
        "Delivery {details} ko kar dein? Haan bolkar confirm karein.",
        "क्या {details} को डिलीवरी तय करूँ? हाँ लिखकर पुष्टि करें।",
        "{details} டெலிவரி ஏற்பாடு செய்யவா? ஆம் என உறுதி செய்யவும்.",
    ],
    "badpin": [
        "That PIN is invalid or outside our service area. Please send a different 6-digit PIN.",
        "Yeh PIN galat hai ya service nahi hai. Doosra 6 digit PIN bhejiye.",
        "यह पिन गलत है या यहाँ सेवा नहीं है। दूसरा 6 अंकों का पिन भेजें।",
        "இந்த அஞ்சல் குறியீடு தவறு அல்லது சேவை இல்லை. வேறு 6 இலக்க குறியீட்டை அனுப்பவும்.",
    ],
    "pincode": [
        "Please send the 6-digit PIN code.",
        "6 digit PIN bhejiye.",
        "6 अंकों का पिन भेजें।",
        "6 இலக்க அஞ்சல் குறியீட்டை அனுப்பவும்.",
    ],
    "line1": [
        "Please send your house or flat number and street.",
        "House ya flat number aur street bhejiye.",
        "मकान या फ्लैट नंबर और गली भेजें।",
        "வீட்டு எண் மற்றும் தெருவை அனுப்பவும்.",
    ],
    "landmark": [
        "What’s a nearby landmark?",
        "Paas ka landmark kya hai?",
        "पास की कोई निशानी बताइए।",
        "அருகிலுள்ள அடையாளம் என்ன?",
    ],
    "address_update": [
        "Update your delivery address to {details}? Reply Yes to confirm.",
        "Address {details} update karein? Haan likhein.",
        "नया पता {details} रखें? हाँ लिखें।",
        "முகவரியை {details} என மாற்றவா? ஆம் என உறுதி செய்யவும்.",
    ],
    "rto": [
        "Should I return this order to the seller? Please confirm with Yes.",
        "Order seller ko wapas bhejein? Haan likh kar confirm karein.",
        "क्या ऑर्डर वापस भेजें? हाँ लिखकर पुष्टि करें।",
        "ஆர்டரைத் திருப்பி அனுப்பவா? ஆம் என உறுதி செய்யவும்.",
    ],
    "prepaid": [
        "Switch from cash to prepaid and request a secure payment link? Reply Yes to confirm.",
        "COD se prepaid karein aur payment link mangwayein? Haan likhein.",
        "नकद की जगह ऑनलाइन भुगतान का लिंक मँगवाएँ? हाँ लिखें।",
        "பணத்திற்குப் பதில் ஆன்லைன் கட்டண இணைப்பைக் கோரவா? ஆம் என உறுதி செய்யவும்.",
    ],
    "done_reattempt": [
        "Confirmed! Your next delivery attempt is scheduled for {details}.",
        "Delivery {details} ke liye confirm ho gayi.",
        "डिलीवरी {details} के लिए तय हो गई है।",
        "{details} டெலிவரி உறுதி செய்யப்பட்டது.",
    ],
    "done_prepaid": [
        "Switched to prepaid. The delivery service will send the payment link separately. Never share your OTP.",
        "Prepaid ho gaya. Payment link alag se aayega. OTP share na karein.",
        "ऑनलाइन भुगतान चुना गया। लिंक अलग से आएगा। ओटीपी न बताएँ।",
        "ஆன்லைன் கட்டணம் தேர்ந்தெடுக்கப்பட்டது. இணைப்பு தனியாக வரும். OTP பகிர வேண்டாம்.",
    ],
    "done_address_update": [
        "Thank you! Your delivery address has been updated.",
        "Shukriya! Address update ho gaya.",
        "धन्यवाद! पता बदल दिया गया है।",
        "நன்றி! முகவரி மாற்றப்பட்டது.",
    ],
    "done_rto": [
        "Understood. The return to the seller is confirmed. Thank you.",
        "Theek hai. Return confirm ho gaya. Shukriya.",
        "वापसी की पुष्टि हो गई है। धन्यवाद।",
        "திருப்பி அனுப்புவது உறுதி செய்யப்பட்டது. நன்றி.",
    ],
    "done_opt_out": [
        "You’ve opted out. We won’t message you again.",
        "Ab aapko messages nahi aayenge.",
        "अब आपको संदेश नहीं भेजे जाएँगे।",
        "இனி உங்களுக்கு செய்திகள் அனுப்ப மாட்டோம்.",
    ],
    "close_politely": [
        "Sorry for the inconvenience. I’ll close this chat. You can contact the delivery support team for help.",
        "Takleef ke liye maaf kijiye. Chat band kar rahe hain. Madad ke liye support se baat karein.",
        "असुविधा के लिए क्षमा करें। चैट बंद कर रहे हैं। मदद के लिए सहायता टीम से संपर्क करें।",
        "சிரமத்திற்கு மன்னிக்கவும். உரையாடலை முடிக்கிறேன். உதவிக்கு ஆதரவுக் குழுவைத் தொடர்புகொள்ளவும்.",
    ],
    "no_promise": [
        "I can’t offer refunds, discounts or free delivery. I can help with your delivery instead.",
        "Refund, discount ya free delivery offer nahi kar sakte. Delivery mein madad kar sakte hain.",
        "मैं रिफंड, छूट या मुफ़्त डिलीवरी नहीं दे सकता। डिलीवरी में कैसे मदद करूँ?",
        "பணம் திரும்புதல், தள்ளுபடி அல்லது இலவச டெலிவரி வழங்க முடியாது. டெலிவரிக்கு உதவலாம்.",
    ],
    "redirect": [
        "I can help with this delivery. Would you like to reschedule, correct your address or return the order?",
        "Delivery ke liye naya time, address change ya return chahiye?",
        "डिलीवरी का समय या पता बदलना है या ऑर्डर वापस भेजना है?",
        "டெலிவரி நேரம் அல்லது முகவரியை மாற்றவா, ஆர்டரைத் திருப்பி அனுப்பவா?",
    ],
    "handoff": [
        "I’ll leave this with our delivery team for review.",
        "Delivery team aapki madad karegi.",
        "हमारी डिलीवरी टीम इसकी जाँच करेगी।",
        "டெலிவரி குழு இதைச் சரிபார்க்கும்.",
    ],
    "reminder": [
        "A quick reminder — do you still need help with your delivery?",
        "Yaad dila rahe hain — delivery mein madad chahiye?",
        "एक याद दिलाना था — डिलीवरी में मदद चाहिए?",
        "நினைவூட்டல் — டெலிவரிக்கு உதவி வேண்டுமா?",
    ],
    "pending": [
        "I’m checking the update with our delivery team. It isn’t confirmed yet.",
        "Team se check kar rahe hain. Abhi confirm nahi hua.",
        "जाँच जारी है। अभी पुष्टि नहीं हुई है।",
        "சரிபார்க்கிறோம். இன்னும் உறுதியாகவில்லை.",
    ],
}


def say(c, key, **kwargs):
    return messages[key][LANGS.index(c["lang"])].format(**kwargs)
