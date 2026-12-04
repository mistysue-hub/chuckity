/* Chuckity.pro: the connection to Firebase (sign-in, saved projects, the helper).
   Loads only when config.js has a firebase block. Hands the page one object, window.FB, then fires "chuckity-fb". */
const CFG = window.CHUCKITY_CONFIG || {};
if (CFG.firebase && CFG.firebase.apiKey) {
  const base = 'https://www.gstatic.com/firebasejs/' + (CFG.sdk || '13.1.0') + '/';
  try {
    const [appM, authM, fs] = await Promise.all([
      import(base + 'firebase-app.js'), import(base + 'firebase-auth.js'), import(base + 'firebase-firestore.js')]);
    const app = appM.initializeApp(CFG.firebase);

    /* App Check: proves a request comes from this page. Must start before anything else talks to Firebase. */
    if (CFG.recaptchaKey) {
      try {
        const ac = await import(base + 'firebase-app-check.js');
        const Provider = CFG.recaptchaKind === 'v3' ? ac.ReCaptchaV3Provider : ac.ReCaptchaEnterpriseProvider;
        ac.initializeAppCheck(app, { provider: new Provider(CFG.recaptchaKey), isTokenAutoRefreshEnabled: true });
      } catch (e) { console.warn('App Check did not start', e); }
    }

    const auth = authM.getAuth(app), db = fs.getFirestore(app);
    const rows = snap => snap.docs.map(d => ({ id: d.id, data: d.data() }));
    const store = {
      get: async p => { const s = await fs.getDoc(fs.doc(db, p)); return s.exists() ? s.data() : null; },
      set: (p, d) => fs.setDoc(fs.doc(db, p), d),
      del: p => fs.deleteDoc(fs.doc(db, p)),
      list: async c => rows(await fs.getDocs(fs.collection(db, c))),
      watch: (c, cb) => fs.onSnapshot(fs.collection(db, c), s => cb(rows(s)), e => console.warn('watch ' + c, e))
    };

    /* the helper: Gemini through Firebase AI Logic. Tries each model in config.js until one answers. */
    let ai = null;
    try {
      const m = await import(base + 'firebase-ai.js');
      const inst = m.getAI(app, { backend: new m.GoogleAIBackend() });
      const models = (Array.isArray(CFG.models) && CFG.models.length) ? CFG.models : ['gemini-2.5-flash'];
      let good = 0;   /* remembers the model that worked, so later questions go straight to it */
      ai = async (system, history, text, onText) => {
        let last = null;
        for (let k = 0; k < models.length; k++) {
          const i = (good + k) % models.length;
          try {
            const model = m.getGenerativeModel(inst, { model: models[i], systemInstruction: system });
            const chat = model.startChat({ history: history.map(h => ({ role: h.role, parts: [{ text: h.text }] })) });
            const r = await chat.sendMessageStream(text);
            let all = '';
            for await (const piece of r.stream) { let t = ''; try { t = piece.text(); } catch (e) {} if (t) { all += t; onText(all); } }
            if (!all) { try { all = (await r.response).text(); } catch (e) {} }
            good = i; return all;
          } catch (e) { last = e; console.warn('helper model ' + models[i], e); if (/app.?check|recaptcha/i.test(String(e && e.message))) break; }
        }
        throw last || new Error('no model answered');
      };
    } catch (e) { console.warn('The helper did not load', e); }

    const provider = new authM.GoogleAuthProvider();
    provider.setCustomParameters({ prompt: 'select_account' });
    window.FB = {
      store, ai,
      signIn: () => authM.signInWithPopup(auth, provider),
      signOut: () => authM.signOut(auth),
      onUser: cb => authM.onAuthStateChanged(auth, u => cb(u ? { uid: u.uid, email: u.email || '', name: u.displayName || '' } : null))
    };
  } catch (e) {
    console.error('Firebase did not load', e);
    window.FB = { error: String(e && e.message || e).slice(0, 120) };
  }
  dispatchEvent(new Event('chuckity-fb'));
}
