# Полный код: падежная нормализация имени события (генитив/датив → именительный)

Пример преобразования названий в
генитиве ед.ч., дативе ед.ч., дативе мн.ч., а также на именительном (no-op).

```python
import pymorphy3
_morph = pymorphy3.MorphAnalyzer()

def normalize_event_name(text: str) -> str:
    """«Второго Московского процесса» → «Второй московский процесс»;
    «образования в СССР Общества…» → «Образование в СССР Общества…»;
    «массовым демонстрациям» → «Массовые демонстрации» (дат. мн.ч.)."""
    words = text.split()
    if not words:
        return text
    first = _morph.parse(words[0])[0]
    out = []
    i = 0
    if first.tag.POS in ("ADJF", "NUMR"):
        # ведущие прилагательные + главное существительное
        adjs, head = [], None
        while i < len(words):
            p = _morph.parse(words[i])[0]
            if p.tag.POS in ("ADJF", "NUMR"):
                adjs.append(p); i += 1
            elif p.tag.POS == "NOUN":
                head = p; i += 1; break
            else:
                break  # предлог/глагол — стоп
        if head is not None:
            gender = head.tag.gender or "masc"
            number = head.tag.number or "sing"
            grams = {"nomn", number}
            if number != "plur":
                grams.add(gender)
            for p in adjs:
                lp = _morph.parse(p.normal_form)[0] or p   # лемма-подход!
                inf = lp.inflect(grams)
                out.append(inf.word if inf else p.normal_form)
            hinf = head.inflect({"nomn", number})          # число сохранить
            out.append(hinf.word if hinf else head.normal_form)
        else:
            out.append(first.normal_form)
    elif first.tag.POS == "NOUN":
        number = first.tag.number or "sing"
        inf = first.inflect({"nomn", number})
        out.append(inf.word if inf else first.normal_form)
        i = 1
    else:
        # VERB/прочее («N лет назад …» — предложение) — слова не трогаем
        out.append(words[0]); i = 1
    out.extend(words[i:])
    out[0] = out[0][:1].upper() + out[0][1:]
    return " ".join(out)
```

## Примеры

| Вход (после среза префикса) | Выход |
|---|---|
| Второго Московского процесса (…) | Второй московский процесс (…) |
| образования в СССР Общества… (ОСОАВИАХИМ) | Образование в СССР Общества… (ОСОАВИАХИМ) |
| всесоюзной переписи населения | Всесоюзная перепись населения |
| Октябрьской революции в Петрограде | Октябрьская революция в Петрограде |
| массовым демонстрациям в Петрограде | Массовые демонстрации в Петрограде |
| рождения … Ф.Э. Дзержинского | Рождение … Ф.Э. Дзержинского |
| начала Русско-турецкой войны 1877-1878 | Начало Русско-турецкой войны 1877-1878 |
| декрету ВЦИК об упразднении… | Декрет ВЦИК об упразднении… |

## Префиксы-годовщины (срез целиком, до нормализации)
Regex для ведущей юбилейной приставки: возраст + «[тому] назад» + предлог:

```
^(\d{1,4})\s*[-–—]?\s*(летие|лет)\s*(?:(?:тому\s+)?назад\s*)?
(?:(?:со\s+дня|с\s+дня|с\s+начала|с\s+момента)\s*)?(.*)$
```

Возраст («90 лет») не теряется — уходит в колонку «Комментарии» («юбилей: 90 лет»).
Пограничное: после среза пусто/<3 слов → исходный текст + «⚠️ проверить название».
