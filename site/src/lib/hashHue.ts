/** Deterministic hue 0–359 from a string (for avatar background). */
export function stringHue(input: string): number {
	let h = 0;
	for (let i = 0; i < input.length; i++) h = (h * 31 + input.charCodeAt(i)) >>> 0;
	return h % 360;
}
