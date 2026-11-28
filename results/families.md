| problem | proved family (symbolic d) | inferred? | runs |
|---|---|---|---|
| conservation | `{'rhs': '0', 'bc': 'sin((pi * (1/4) * Sum(Indexed(x, i), i, 1, d)))', 'space_coeff': '-1', 'time_coeff': '(pi * (1/4) * d)'}` | inferred | 10 |
| conservation | `{'rhs': '0', 'bc': 'sin((1/4 * pi * Sum(Indexed(x, i), i, 1, d)))', 'space_coeff': '-1', 'time_coeff': '(1/4 * pi * d)'}` | inferred | 10 |
| conservation | `{'rhs': '0', 'bc': 'sin((pi * Sum(Indexed(x, i), i, 1, d) * d^-1))', 'space_coeff': '-1', 'time_coeff': 'pi'}` | inferred | 3 |
| conservation | `{'rhs': '0', 'bc': 'sin((pi * 4 * Sum(Indexed(x, i), i, 1, d) * d^-1))', 'space_coeff': '-1', 'time_coeff': '(pi * 4)'}` | inferred | 3 |
| conservation (paper family given) | `{'rhs': '0', 'bc': 'sin((pi * (1/4) * Sum(Indexed(x, i), i, 1, d)))', 'time_coeff': '(pi * (1/4) * d)', 'space_coeff': '-1'}` | given | 15 |
| conservation (paper family given) | `{'rhs': '0', 'bc': 'sin((1/4 * pi * Sum(Indexed(x, i), i, 1, d)))', 'time_coeff': '(1/4 * pi * d)', 'space_coeff': '-1'}` | given | 11 |
| conservation_text | `{'rhs': '0', 'bc': 'sin((1/4 * pi * Sum(Indexed(x, i), i, 1, d)))', 'space_coeff': '-1', 'time_coeff': '(1/4 * pi * d)'}` | inferred | 4 |
| conservation_text | `{'rhs': '0', 'bc': 'sin((pi * (1/4) * Sum(Indexed(x, i), i, 1, d)))', 'space_coeff': '-1', 'time_coeff': '(pi * (1/4) * d)'}` | inferred | 3 |
| conservation_text (paper family given) | `{'rhs': '0', 'bc': 'sin((1/4 * pi * Sum(Indexed(x, i), i, 1, d)))', 'time_coeff': '(1/4 * pi * d)', 'space_coeff': '-1'}` | given | 4 |
| conservation_text (paper family given) | `{'rhs': '0', 'bc': 'sin((pi * (1/4) * Sum(Indexed(x, i), i, 1, d)))', 'time_coeff': '(pi * (1/4) * d)', 'space_coeff': '-1'}` | given | 3 |
| eigen | `{'potential': 'Sum(Indexed(x, i)^2, i, 1, d)', 'eigenvalue': 'd'}` | inferred | 27 |
| nls | `{'rhs': '0', 'potential': '((-1/9 * exp((2 * Sum(cos(Indexed(x, i)), i, 1, d) * d^-1))) + (Sum(sin(Indexed(x, i))^2, i, 1, d) * d^-2) + (-1 * Sum(cos(Indexed(x, i)), i, 1, d) * d^-1))'}` | inferred | 15 |
| nls | `{'rhs': '0', 'potential': '((Sum(sin(Indexed(x, i))^2, i, 1, d) * d^-2) + (-1 * Sum(cos(Indexed(x, i)), i, 1, d) * d^-1) + (-1/9 * exp((2 * Sum(cos(Indexed(x, i)), i, 1, d) * d^-1))))'}` | inferred | 9 |
| pide4 | `{'rhs': '39003/100000', 'bc': '(Sum(Indexed(x, i)^2, i, 1, d) * d^-1)'}` | inferred | 45 |
| pide4_tdnn | `{'rhs': '9303/100000', 'bc': '(Sum(Indexed(x, i)^2, i, 1, d) * d^-1)'}` | inferred | 9 |
| pide5 | `{'rhs': '(d^-1 * (1/1000000000) * (-40000000 + (Sum(Indexed(x, i)^2, i, 1, d)^(3/2) * 50000000) + (d * 380000003)))', 'bc': '(Sum(Indexed(x, i)^2, i, 1, d) * d^-1)'}` | given | 12 |
| pide5_tdnn | `{'rhs': '(d^-1 * (1/100000) * (-4000 + (Sum(Indexed(x, i)^2, i, 1, d)^(3/2) * 5000) + (d * 8303)))', 'bc': '(Sum(Indexed(x, i)^2, i, 1, d) * d^-1)'}` | given | 12 |
| poisson | `{'rhs': '(-1 * d)', 'bc': '(1/2 * Sum(Indexed(x, i)^2, i, 1, d))'}` | inferred | 15 |
