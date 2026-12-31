// Mirrors the rules enforced by the API; the temporary password is compared there.
export const passwordRules = [
  ["Entre 15 y 128 caracteres", (v) => v.length >= 15 && v.length <= 128],
  ["Una letra mayúscula", (v) => /\p{Lu}/u.test(v)],
  ["Una letra minúscula", (v) => /\p{Ll}/u.test(v)],
  ["Un número", (v) => /\p{Nd}/u.test(v)],
];
export const validPassword = (value) =>
  passwordRules.every(([, test]) => test(value));

// Characters that are easy to confuse when read aloud or copied are left out.
const alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnpqrstuvwxyz23456789";
export function generatePassword() {
  const limit = 256 - (256 % alphabet.length);
  for (;;) {
    let text = "";
    while (text.length < 20)
      for (const byte of crypto.getRandomValues(new Uint8Array(32)))
        if (byte < limit && text.length < 20)
          text += alphabet[byte % alphabet.length];
    const password = text.match(/.{5}/g).join("-");
    if (validPassword(password)) return password;
  }
}
