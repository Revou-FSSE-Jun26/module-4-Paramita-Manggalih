export type ProfileFieldErrors = {
  name?: string;
  email?: string;
};

export type ProfileFormValues = {
  name: string;
  email: string;
};

export type ProfileValidationResult =
  | { ok: true; values: ProfileFormValues }
  | { ok: false; errors: ProfileFieldErrors };

const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

export function validateProfileForm(
  name: string,
  email: string,
): ProfileValidationResult {
  const normalizedName = name.trim();
  const normalizedEmail = email.trim();
  const errors: ProfileFieldErrors = {};

  if (!normalizedName) {
    errors.name = "Nama wajib diisi.";
  } else if (normalizedName.length > 120) {
    errors.name = "Nama maksimal 120 karakter.";
  }

  if (!normalizedEmail) {
    errors.email = "Email wajib diisi.";
  } else if (normalizedEmail.length > 255) {
    errors.email = "Email maksimal 255 karakter.";
  } else if (!EMAIL_PATTERN.test(normalizedEmail)) {
    errors.email = "Masukkan alamat email yang valid.";
  }

  if (Object.keys(errors).length > 0) {
    return { ok: false, errors };
  }

  return {
    ok: true,
    values: {
      name: normalizedName,
      email: normalizedEmail,
    },
  };
}