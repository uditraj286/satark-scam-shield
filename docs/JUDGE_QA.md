# 10 judge sawaal aur imaandaar jawab

**1. Ye kitna accurate hai?**
Team ke khud likhe 100 messages par: 50 scams mein se 48 Scam, 2 Suspicious, koi Safe nahi. 50 asli mein se 44 Safe, 6 Suspicious, koi Scam nahi. Par ye chhota test hai: web se liye 71 mushkil scams mein se 22 Safe nikal gaye.

Logon ke report kiye 282 asli Indian SMS par: 155 scams mein se 151 par chetavni di (128 Scam, 23 Suspicious), 4 chhoot gaye. 127 asli messages mein se 5 ko galti se Scam bola (pehli baar mein 6, ek ko dekhkar theek kiya). Dhyan rahe: model ne isi source ke doosre messages dekhe hain, aur labels AI ki madad se lage hain. Isliye bilkul naye messages par score kam ho sakta hai: hamari 100 messages ki alag list mein 93 mein se 87 par chetavni aayi.

**2. Kya ye asli scam messages par train hua hai?**
Kuch hissa. English mein kaafi asli SMS hain, aur v3 mein logon ke report kiye asli Indian SMS bhi jode. Par Hindi aur Hinglish ka zyadatar data ab bhi synthetic hai. Privacy ki wajah se humne kisi ke private messages nahi liye.

**3. ChatGPT se kyun nahi pooch lete?**
Hamara tool bina internet chalta hai aur message laptop se bahar nahi jata. Aur wo hamesha bata sakta hai ki kaunsa red flag mila. ChatGPT se humne accuracy compare nahi ki, isliye ye nahi kahenge ki hum usse behtar hain.

**4. Phir isme AI kahan hai?**
Do chhote machine learning models hain, jo is project mein train hue: ek batata hai kitna scam jaisa hai, doosra kaunsa type. Clustering se humne scam ke types samjhe. Saath mein 21 red flags ke rules hain, jo AI nahi hain.

**5. LLM kyun band hai?**
Humne chhota Qwen model test kiya. 30 mein se 15 wajah galat ya tooti hui thi. Safety tool mein galat wajah dena, koi wajah na dene se bura hai.

**6. Scammer rules jaan le to bach sakta hai?**
Haan, kuch had tak. Wo shabd badal sakta hai. Classifier thodi madad karta hai, par naye style par wo kamzor hai: ek test mein, jis source ko usne kabhi nahi dekha tha, uske 100 mein se lagbhag 26 messages par galti ki. Rules update karte rehna padega.

**7. Galti se "Safe" bol de to?**
Ye sabse badi galti hai. Isliye Safe card par bhi likha hai ki hum galat ho sakte hain, aur OTP/PIN kabhi na batayein. Ye tool salah deta hai, guarantee nahi.

**8. Mere message ka kya hota hai?**
Sirf is laptop ki memory mein check hota hai. Na save, na log, na internet par. Iske liye automatic test bhi hai.

**9. "Suspicious" bolna bachna nahi hai?**
Nahi. Jab rules aur classifier sehmat nahi hote, sach yahi hai ki hum pakka nahi jaante. Tab sahi salah hai: ruko, aur official number se poocho.

**10. Ye sab aapne khud banaya?**
Humne AI coding assistant (Claude) ki madad se banaya. Usne code aur kuch synthetic examples likhe. Hamari taraf se idea, faisle aur testing thi. *(Isse apni team ke asli kaam ke hisaab se badlein, aur wahi bolein jo aap khud samjha sakte hain.)*

## 1,000 aur messages jodne se model behtar hua?

Naye tarah ke messages par haan: 71 mein se chhoote scam 24 se 7. Par purane teen test par khatarnak galtiyan 20 se 23 ho gayin. Humne niyam pehle likha tha ki purana kharab nahi hona chahiye, isliye naya model live nahi kiya. Numbers `RESULTS.md` mein hain.
