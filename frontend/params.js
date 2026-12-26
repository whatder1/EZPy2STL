// ------------------------------------------------------------
// PARAMETER PARSING (pure logic, no DOM)
//
// Detects top-level constant assignments in a script
// (NAME = literal_value  # optional comment) so they can be exposed
// as form controls. Split out from app.js specifically so this logic
// is testable with a plain Node test runner -- no browser needed.
// ------------------------------------------------------------

export const PARAM_LINE_PATTERN =
    /^([A-Z][A-Z0-9_]*)\s*=\s*(.+?)\s*(#.*)?$/;


// Python float/int literals a person would hand-tune: 8, 0.8, .8, 8.,
// -.8, 1e-3. (Not hex, underscores or complex -- those stay uneditable.)
const NUMBER_LITERAL =
    /^-?(\d+(\.\d*)?|\.\d+)([eE][+-]?\d+)?$/;


export function parseParams(scriptText) {

    const lines =
        scriptText.split("\n");

    const params = [];

    for (let i = 0; i < lines.length; i++) {

        const line = lines[i];

        // Only bare (non-indented) lines count as top-level constants --
        // this naturally skips anything inside a function/class body.
        if (/^\s/.test(line) || !line.trim()) {
            continue;
        }

        const match =
            line.match(PARAM_LINE_PATTERN);

        if (!match) {
            continue;
        }

        const [, name, rawValue, rawComment] = match;

        let type = null;
        let value = null;

        if (/^(True|False)$/.test(rawValue)) {

            type = "bool";
            value = rawValue === "True";

        } else if (NUMBER_LITERAL.test(rawValue)) {

            type = "number";
            value = Number(rawValue);

        } else if (/^(['"]).*\1$/.test(rawValue)) {

            type = "string";
            value = rawValue.slice(1, -1);
        }

        // Anything else (expressions, list comprehensions, function
        // calls referencing other constants) is left alone -- it's
        // derived, not a raw literal a person would hand-tune.
        if (type === null) {
            continue;
        }

        params.push({
            lineIndex: i,
            name: name,
            type: type,
            value: value,
            isFloat: type === "number" && /[.eE]/.test(rawValue),
            quote: type === "string" ? rawValue[0] : null,
            comment:
                rawComment
                    ? rawComment.replace(/^#\s*/, "")
                    : ""
        });
    }

    return params;
}


export function formatParamLabel(name) {

    return name
        .toLowerCase()
        .split("_")
        .map(word => word.charAt(0).toUpperCase() + word.slice(1))
        .join(" ");
}


export function formatParamLine(param, newValue) {

    let formattedValue;

    if (param.type === "bool") {
        formattedValue = newValue ? "True" : "False";
    } else if (param.type === "string") {
        formattedValue = param.quote + newValue + param.quote;
    } else {
        formattedValue = String(newValue);
    }

    const commentSuffix =
        param.comment ? "  # " + param.comment : "";

    return `${param.name} = ${formattedValue}${commentSuffix}`;
}


// A picked file path is written into the script as a Python string. Windows
// paths use backslashes, which Python would read as escapes ("C:\Users" is a
// syntax error), but Windows Python accepts forward slashes everywhere, so
// switch to those. Returns null if the path still can't be written safely.
export function pathForScript(chosen, quote) {
    const path = String(chosen).replace(/\\/g, "/");
    return path.includes(quote) ? null : path;
}

// A string constant gets a "Browse..." button (native file picker) when its
// name ends in IMAGE / PATH / FILE, or its comment carries a [browse] tag.
export const FILE_PARAM_NAME = /(IMAGE|PATH|FILE)$/;


export function isFilePathParam(param) {

    return param.type === "string" && (
        FILE_PARAM_NAME.test(param.name) ||
        /\[browse\]/i.test(param.comment)
    );
}


// Comment tags that drive the Parameters panel. They live inside the
// script's own `# comment`, so a script stays plain, runnable Python:
//
//   [browse]              string param gets a Browse... file picker
//   [choice: a|b|c]       string param is shown as a dropdown of a, b, c
//   [when NAME=value]     row is only shown while parameter NAME == value
//                         (so a "text" group disappears when "image" is picked)
//
// The tags are markers for the UI, not hint text: displayComment hides them,
// but the stored comment keeps them, so saving a changed value never drops one.

const CHOICE_TAG = /\[choice:\s*([^\]]+)\]/i;
const WHEN_TAG = /\[when\s+([A-Za-z_][A-Za-z0-9_]*)\s*=\s*([^\]]+?)\s*\]/i;


// Allowed values for a [choice: a|b|c] string param, or null.
export function parseChoices(param) {

    if (param.type !== "string") {
        return null;
    }

    const match = param.comment.match(CHOICE_TAG);

    if (!match) {
        return null;
    }

    const choices = match[1]
        .split("|")
        .map(choice => choice.trim())
        .filter(choice => choice.length > 0);

    return choices.length >= 2 ? choices : null;
}


// {name, value} from a [when NAME=value] tag, or null.
export function parseWhen(param) {

    const match = param.comment.match(WHEN_TAG);

    return match ? { name: match[1], value: match[2] } : null;
}


// Should this row be shown, given every parsed param? No tag -> always.
// An unknown controlling name -> shown (never hide something because of a
// typo). Compared case-insensitively as text, so True/true both match a bool.
export function isParamVisible(param, allParams) {

    const when = parseWhen(param);

    if (!when) {
        return true;
    }

    const controller = allParams.find(p => p.name === when.name);

    if (!controller) {
        return true;
    }

    return String(controller.value).toLowerCase() === when.value.toLowerCase();
}


// Hint text shown under the label, with the UI tags removed.
export function displayComment(comment) {

    return comment
        .replace(/\s*\[browse\]\s*/i, " ")
        .replace(new RegExp("\\s*" + CHOICE_TAG.source + "\\s*", "i"), " ")
        .replace(new RegExp("\\s*" + WHEN_TAG.source + "\\s*", "i"), " ")
        .trim();
}
