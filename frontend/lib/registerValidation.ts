export type RegisterFieldErrors = {
  name?: string;
  email?: string;
  password?: string;
};

export type ValidatedRegisterValues = {
  name: string;
  email: string;
  password: string;
};

export type RegisterValidationResult =
  | { ok: true; values: ValidatedRegisterValues }
  | { ok: false; errors: RegisterFieldErrors };

const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

/** Validate registration fields consistently with the public registration contract. */
export function validateRegisterForm(
  nameInput: string,
  emailInput: string,
  password: string,
): RegisterValidationResult {
  const name = nameInput.trim();
  const email = emailInput.trim();
  const errors: RegisterFieldErrors = {};

  if (!name) {
    errors.name = 'Nama wajib diisi.';
  } else if (name.length > 120) {
    errors.name = 'Nama maksimal 120 karakter.';
  }

  if (!email) {
    errors.email = 'Email wajib diisi.';
  } else if (email.length > 255 || !EMAIL_PATTERN.test(email)) {
    errors.email = 'Masukkan alamat email yang valid.';
  }

  if (password.length === 0) {
    errors.password = 'Password wajib diisi.';
  }

  if (Object.keys(errors).length > 0) {
    return { ok: false, errors };
  }

  return { ok: true, values: { name, email, password } };
}
