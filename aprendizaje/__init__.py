"""Motor de autoaprendizaje de Lupa Ciudadana.

Repasa hacia atrás todo lo que ya se trató (historico/) y saca reglas simples
que después corren gratis todos los días, sin IA:

- palabras nuevas para los temas "de la vida diaria" (config/temas_cotidianos.yaml),
- el nombre común de las leyes que se citan por número ("Ley 20.628" es la de
  Ganancias),
- abreviaturas y comienzos de título que conviene traducir (config/glosario.yaml).

De vez en cuando, a mano, una corrida con IA revisa lo que las reglas no
resuelven y propone mejoras en un PR. Ver docs/APRENDIZAJE.md.
"""
