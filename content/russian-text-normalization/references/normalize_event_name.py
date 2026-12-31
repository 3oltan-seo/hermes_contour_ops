# Нормализация «имени события» к именительному падежу (pymorphy3, лемма-подход).
# Рабочие примеры (источник -> результат):
#   «Второго Московского процесса»   -> «Второй московский процесс»
#   «образования в СССР Общества…»   -> «Образование в СССР Общества…»
#   «массовым демонстрациям»         -> «Массовые демонстрации»
#   «всесоюзной переписи населения»  -> «Всесоюзная перепись населения»
#   «декрету ВЦИК»                   -> «Декрет ВЦИК»
#   «начала Русско-турецкой войны»   -> «Начало Русско-турецкой войны» (хвост-генитив не тронут)
#   «Исполнительный комитет издал…»  -> без изменений (VERB-ветка: предложение не трогаем)

import pymorphy3

_MORPH = pymorphy3.MorphAnalyzer()


def normalize_event_name(text: str) -> str:
    t = " ".join(text.split())
    if not t:
        return t
    words = t.split()

    def _p(w):
        ps = _MORPH.parse(w)
        return ps[0] if ps else None

    first = _p(words[0])
    if first is None:
        return t
    out = []
    i = 0
    if first.tag.POS in ("ADJF", "NUMR"):
        # ведущие прилагательные + главное существительное
        adjs, head = [], None
        while i < len(words):
            p = _p(words[i])
            if p is None:
                break
            if p.tag.POS in ("ADJF", "NUMR"):
                adjs.append(p)
                i += 1
            elif p.tag.POS == "NOUN":
                head = p
                i += 1
                break
            else:
                break
        if head is not None:
            gender = head.tag.gender or "masc"
            number = head.tag.number or "sing"
            grams = {"nomn", number}
            if number != "plur":
                grams.add(gender)
            for p in adjs:
                lp = _p(p.normal_form) or p      # лемма -> снимает неоднозначность
                inf = lp.inflect(grams)
                out.append(inf.word if inf else p.normal_form)
            hinf = head.inflect({"nomn", number})  # сохранить число
            out.append(hinf.word if hinf else head.normal_form)
        else:
            out.append(first.normal_form)
    elif first.tag.POS == "NOUN":
        number = first.tag.number or "sing"
        inf = first.inflect({"nomn", number})
        out.append(inf.word if inf else first.normal_form)
        i = 1
    else:
        out.append(words[0])   # VERB/прочее — не трогаем, только капитализация
        i = 1
    out.extend(words[i:])
    out[0] = out[0][:1].upper() + out[0][1:]
    return " ".join(out)
