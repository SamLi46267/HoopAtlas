export const CM_PER_INCH = 2.54;
export const KG_PER_POUND = 0.45359237;
export const KM_PER_MILE = 1.609344;

export function splitInches(value: number) {
  const rounded = Math.round(value * 100) / 100;
  const feet = Math.floor(rounded / 12);
  return { feet, inches: Math.round((rounded - feet * 12) * 100) / 100 };
}

export function joinInches(feet: string, inches: string): number | '' {
  if (!feet.trim() || !inches.trim()) return '';
  const whole = Number(feet);
  const remainder = Number(inches);
  return Number.isInteger(whole) && whole >= 0 && Number.isFinite(remainder) && remainder >= 0 && remainder < 12
    ? whole * 12 + remainder : '';
}

export function fromCentimeters(value: string): number | '' {
  if (!value.trim() || !Number.isFinite(Number(value))) return '';
  return Math.round(Number(value) / CM_PER_INCH * 1e6) / 1e6;
}
