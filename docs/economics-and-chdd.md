# CHDD, NPV и экономика

## Economic authority

Единственный authority runtime-экономики — immutable organizer Python
implementation через <code>OfficialChddAdapter</code>. Optimizer не считает
экономику сам, surrogate не предсказывает authoritative NPV, а LLM не имеет
доступа к CHDD formula.

Для каждого baseline и candidate используется один и тот же adapter. Так delta
остаётся сравнением результатов одного economic authority.

## Pipeline

~~~text
provider trajectory
  -> supported CHDD input rows
  -> negative-row filtering and normalization
  -> monthly economic rows
  -> annual profit-tax allocation
  -> discounted FCF
  -> Official CHDD
~~~

Текущая implementation version: <code>7.0.2-negative-row-filter</code>. Валюта
CHDD в runtime — M RUB.

## Что входит в расчёт

Official implementation учитывает:

- oil revenue: oil volume times <code>oilPriceRubT</code>;
- deductions from oil volume;
- oil OPEX;
- liquid OPEX;
- injection OPEX;
- active-well fund OPEX;
- pump/ESP operation and pump CAPEX;
- start/stop cost;
- producer-to-injector conversion cost;
- property tax;
- profit tax;
- other configured included/excluded EBITDA components;
- free cash flow and annual discounting by WACC.

Текущие default assumptions в organizer implementation включают oil price
28,000 RUB/t, deductions 19,600 RUB/t, oil OPEX 40 RUB/t, liquid OPEX
100 RUB/m3, injection OPEX 30 RUB/m3, profit tax 25%, property tax 2.2% и
WACC 10%. Runtime locks сохраняют methodology-critical values; проект не
вводит correction factors.

Технические детали и exact formulas находятся в preserved organizer source:
[<code>chdd_model.py</code>](../external/organizer/chdd/original/extracted/CHDD_PYTHON/chdd_model.py).
Проектный adapter и audit fields: [CHDD_AND_REPLAY.md](CHDD_AND_REPLAY.md).

## Discount basis

Calculation start определяется входным расчетным годом. Discount factor для
года считается относительно start year; в стартовом году factor равен 1.
CHDD — сумма discounted monthly/annual FCF в пределах input data и выбранного
calculation start.

## Что означает decomposition

Run report сохраняет Official CHDD basis и decomposition: discounted inflow,
outflow, revenue, costs, deductions, profit tax, FCF, event counts и
negative-row diagnostics. Это audit output исходного calculator, а не вторая
формула и не causal attribution.

## Три разных значения

| Label | Источник | Как интерпретировать |
|---|---|---|
| <code>PREDICTED_SURROGATE</code> | provider-predicted trajectory + Official CHDD | development screening |
| <code>PROVISIONAL_STRICT_OPM</code> | local pinned OPM trajectory + Official CHDD | bounded local physical evidence |
| <code>ORGANIZER_REFERENCE</code> | labeled external/reference value | не подтвержденный локальный replay |

Canonical predicted values 5185.243088568884 -> 5233.225587624789 M RUB и
H14 physical values 11773.948156824054 -> 11918.286708230084 M RUB относятся
к разным trajectory surfaces и не образуют одну uplift-метрику.

## Parity limitations

Каталог [chdd_parity](../experiments/chdd_parity/) содержит evidence register и
arithmetic comparisons для разных simulator/time bases. Model Z rebased
residual и Model Y parity gap остаются open evidence issues. Они не
превращаются в hardcoded correction factor и не скрываются за predicted result.

Research sensitivity analysis и historical control priors должны читаться как
отдельные evidence. Они не являются заменой Official CHDD и не меняют
production defaults.
