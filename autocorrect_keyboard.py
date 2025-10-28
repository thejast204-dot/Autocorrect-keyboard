"""
Simple Autocorrect Keyboard (command-line)
- Detects misspelled words using pyspellchecker
- Shows suggestions and returns an autocorrected sentence
- Preserves punctuation and capitalization
"""

from spellchecker import SpellChecker
import regex as re

# Initialize spellchecker (English). You can change language by providing word frequency files.
spell = SpellChecker(language='en')

# Optional: add domain-specific words to the dictionary
CUSTOM_WORDS = ["TensorFlow", "PyTorch", "ShadowFox", "Thejas"]
for w in CUSTOM_WORDS:
    spell.word_frequency.add(w.lower())

# Tokenize while keeping punctuation as separate tokens
TOKEN_RE = re.compile(r"\w+|[^\w\s]", re.UNICODE)

def tokenize(text):
    return TOKEN_RE.findall(text)

def is_title_case(word):
    return word[0].isupper() and word[1:].islower() if len(word) > 1 else word[0].isupper()

def restore_case(original, corrected):
    # If original was all caps, keep it all caps
    if original.isupper():
        return corrected.upper()
    # If original was title case (First), keep it title
    if is_title_case(original):
        return corrected.capitalize()
    # else return lower (as returned)
    return corrected

def suggest_and_correct_word(word):
    """
    Returns (is_misspelled:boolean, suggestions:list, correction:str)
    """
    lowered = word.lower()
    if not lowered.isalpha():  # not a pure word (numbers etc.)
        return False, [], word

    if lowered in spell:
        return False, [], word  # known word

    # get candidates (set) and ranked suggestions using edit distance frequency heuristic
    candidates = spell.candidates(lowered)
    # SpellChecker has .word_frequency and .frequency but we'll sort suggestions by probability
    suggestions = list(spell.candidates(lowered))
    # Best guess automatic correction
    correction = spell.correction(lowered) or word
    # Restore case
    correction = restore_case(word, correction)
    return True, suggestions, correction

def autocorrect_sentence(sentence, interactive=False):
    """
    If interactive=True: ask user to accept or choose suggestions for each misspelling.
    Returns corrected_sentence, details_list
    details_list: list of dicts {token_index, original, is_misspelled, suggestions, chosen}
    """
    tokens = tokenize(sentence)
    corrected_tokens = tokens.copy()
    details = []

    for i, tok in enumerate(tokens):
        # consider only alphabetic tokens for spellchecking (skip punctuation & numbers)
        # but keep tokens like "won't" split into "won" and "'" and "t" by tokenizer above
        if not re.match(r"^[A-Za-z]+$", tok):
            details.append({"idx": i, "original": tok, "is_misspelled": False, "suggestions": [], "chosen": tok})
            continue

        is_miss, suggestions, auto_corr = suggest_and_correct_word(tok)
        chosen = auto_corr

        if is_miss and interactive:
            # Interactive selection
            print(f"\nMisspelled: '{tok}' — suggestions: {suggestions}")
            print(f"Auto-suggested correction: '{auto_corr}'")
            print("Options: (a) accept auto-correction, (s) show suggestions, (k) keep original")
            resp = input("Enter choice [a/s/k]: ").strip().lower()
            if resp == "s":
                # present numbered suggestions
                if not suggestions:
                    print("No suggestions available. Keeping original.")
                    chosen = tok
                else:
                    for idx, s in enumerate(suggestions, 1):
                        print(f"{idx}. {restore_case(tok, s)}")
                    pick = input("Choose number to use (or press Enter to keep original): ").strip()
                    if pick.isdigit() and 1 <= int(pick) <= len(suggestions):
                        chosen = restore_case(tok, suggestions[int(pick)-1])
                    else:
                        chosen = tok
            elif resp == "k":
                chosen = tok
            else:
                chosen = auto_corr
        else:
            # Non-interactive: just use auto-correction
            chosen = auto_corr if is_miss else tok

        corrected_tokens[i] = chosen
        details.append({"idx": i, "original": tok, "is_misspelled": is_miss, "suggestions": suggestions, "chosen": chosen})

    # Reconstruct text — naive join that adds spaces between word tokens, but not before punctuation
    out = ""
    for tok in corrected_tokens:
        if re.match(r"^[^\w\s]$", tok):  # punctuation
            out = out + tok
        else:
            if out and not out.endswith(" "):
                out = out + " "
            out = out + tok
    return out.strip(), details

def demo():
    print("Autocorrect Keyboard Demo\nType a sentence and press Enter (type 'exit' to quit).")
    while True:
        s = input("\nEnter sentence: ").strip()
        if s.lower() in ("exit", "quit"):
            break
        corrected, details = autocorrect_sentence(s, interactive=False)
        print("\nCorrected sentence:")
        print(corrected)
        # Show a small summary
        mistakes = [d for d in details if d["is_misspelled"]]
        if mistakes:
            print("\nSummary of corrections:")
            for d in mistakes:
                print(f" - {d['original']}  ->  {d['chosen']}  (suggestions: {d['suggestions']})")
        else:
            print("\nNo mistakes found.")

if __name__ == "__main__":
    demo()