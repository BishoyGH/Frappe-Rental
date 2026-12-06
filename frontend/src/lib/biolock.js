// Biometric unlock for the installed app (F167). A convenience lock on this device: the phone's fingerprint or face
// check (WebAuthn, platform authenticator) must pass before the app shows, at start and after it has been out of
// sight for a few minutes. It does not replace the sign-in: the session cookie is unchanged, so this protects
// against a borrowed unlocked phone, not against someone who already has the session. Needs https.
import { ref } from 'vue'

const KEY = 'rental-biolock'
const IDLE_MS = 2 * 60 * 1000

const b64 = (buf) => btoa(String.fromCharCode(...new Uint8Array(buf)))
const unb64 = (s) => Uint8Array.from(atob(s), (c) => c.charCodeAt(0))
const challenge = () => crypto.getRandomValues(new Uint8Array(32))

function stored() {
  try {
    return localStorage.getItem(KEY) || ''
  } catch {
    return ''
  }
}

export const enabled = ref(!!stored())
export const locked = ref(!!stored())

export async function supported() {
  try {
    return !!(window.PublicKeyCredential && (await PublicKeyCredential.isUserVerifyingPlatformAuthenticatorAvailable()))
  } catch {
    return false
  }
}

export async function enable(userName = 'rental') {
  const cred = await navigator.credentials.create({
    publicKey: {
      challenge: challenge(),
      rp: { name: 'Rental' },
      user: { id: crypto.getRandomValues(new Uint8Array(16)), name: userName, displayName: userName },
      pubKeyCredParams: [{ type: 'public-key', alg: -7 }, { type: 'public-key', alg: -257 }],
      authenticatorSelection: { authenticatorAttachment: 'platform', userVerification: 'required' },
      timeout: 60000,
    },
  })
  localStorage.setItem(KEY, b64(cred.rawId))
  enabled.value = true
  locked.value = false
}

export function disable() {
  try {
    localStorage.removeItem(KEY)
  } catch {
    /* nothing stored */
  }
  enabled.value = false
  locked.value = false
}

export async function unlock() {
  const id = stored()
  if (!id) return (locked.value = false)
  await navigator.credentials.get({
    publicKey: { challenge: challenge(), allowCredentials: [{ type: 'public-key', id: unb64(id) }], userVerification: 'required', timeout: 60000 },
  })
  locked.value = false
}

export function watchIdle() {
  let hiddenAt = 0
  document.addEventListener('visibilitychange', () => {
    if (document.hidden) hiddenAt = Date.now()
    else if (enabled.value && hiddenAt && Date.now() - hiddenAt > IDLE_MS) locked.value = true
  })
}
