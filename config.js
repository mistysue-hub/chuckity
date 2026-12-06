/* Chuckity.pro settings. This is the only file that changes when the Firebase project changes.
   The firebase block is the one the Firebase console shows under Project settings > Your apps > Web app.
   It is not a password: who may read and write is decided by the sign-in list and the rules in firestore.rules. */
window.CHUCKITY_CONFIG = {
  firebase: {
    apiKey: "AIzaSyAX2egKnZ4fKLd_Ye2m7LNYFX2tmDtFBiE",
    authDomain: "family-world-be006.firebaseapp.com",
    projectId: "family-world-be006",
    storageBucket: "family-world-be006.firebasestorage.app",
    messagingSenderId: "1035368568489",
    appId: "1:1035368568489:web:0b414b4ca9923586197bb8"
  },
  recaptchaKey: '6LczND8uAAAAAJHpjw1lPJgNxIZEmKO6MbFMVzjQ',          /* App Check site key (needed for the helper once App Check is enforced) */
  recaptchaKind: 'enterprise', /* 'enterprise' or 'v3', matching the kind of key above */
  models: ['gemini-4-hydrogen', 'gemini-3.8-flash', 'gemini-3.5-flash-lite'],  /* tried in order until one answers */
  helperPerDay: 80,          /* helper questions per person per day */
  sdk: '13.1.0'              /* Firebase web SDK version loaded from gstatic.com */
};
