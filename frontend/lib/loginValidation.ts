export type LoginFieldErrors = {
  email?: string;
  password?: string;
};

export type ValidatedLoginValues = {
  email: string;
  password: string;
};

export type LoginValidationResult =
  | { ok: true; values: ValidatedLoginValues }
  | { ok: false; errors: LoginFieldErrors };

const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

/** Validate login fields locally without changing the password value. */
export function validateLoginForm(emailInput: string, password: string): LoginValidationResult {
  const email = emailInput.trim();
  const errors: LoginFieldErrors = {};

  if (!email) {
    errors.email = "Email wajib diisi.";
  } else if (!EMAIL_PATTERN.test(email)) {
    errors.email = "Masukkan alamat email yang valid.";
  }

  if (password.length === 0) {
    errors.password = "Password wajib diisi.";
  }

  if (Object.keys(errors).length > 0) {
    return { ok: false, errors };
  }

  return { ok: true, values: { email, password } };
}