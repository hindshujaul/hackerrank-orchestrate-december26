# Evaluation of `output.csv`

500 cases graded; LLM judge on 30 of them. PASS: 299, PASS (warnings): 191, REVIEW: 10

## Output contract

- Header matches the published columns: True
- Missing cases: 0 []
- Unknown cases: []; duplicates: []

## Checks

| check | pass | warn | fail | skip |
|---|---|---|---|---|
| D1_budget | 500 | 0 | 0 | 0 |
| D2_scope | 500 | 0 | 0 | 0 |
| D3_campaign | 500 | 0 | 0 | 0 |
| D4_caps | 500 | 0 | 0 | 0 |
| D5_secondary | 500 | 0 | 0 | 0 |
| D6_follows | 404 | 1 | 0 | 0 |
| E0_json | 500 | 0 | 0 | 0 |
| E1_cites | 500 | 0 | 0 | 0 |
| E2_sources | 500 | 0 | 0 | 0 |
| E3_cutoff | 500 | 0 | 0 | 0 |
| E4_funded | 496 | 4 | 0 | 0 |
| E5_completed | 95 | 1 | 0 | 404 |
| E6_called | 1500 | 0 | 0 | 0 |
| E7_cited | 500 | 0 | 0 | 0 |
| E8_creative | 121 | 0 | 0 | 379 |
| E9_tool | 322 | 178 | 0 | 0 |
| J_answers | 30 | 0 | 0 | 0 |
| J_creative | 10 | 0 | 4 | 16 |
| J_decision | 29 | 1 | 0 | 0 |
| J_evidence | 30 | 0 | 0 | 0 |
| J_metric | 28 | 2 | 0 | 0 |
| J_test | 8 | 0 | 5 | 17 |
| J_unsupported | 0 | 8 | 0 | 0 |
| J_verdict | 0 | 0 | 0 | 30 |
| R1_metric | 1042 | 47 | 5 | 0 |
| R2_comparison | 95 | 0 | 0 | 0 |
| R3_proposed | 165 | 0 | 1 | 0 |

## Verdict per case

| case_id | verdict | evidence | reasoning | decision | judge | reason |
|---|---|---|---|---|---|---|
| case_36 | PASS (warnings) | 1.0 | 0.5 | 1.0 | 1.0 | R1_metric_0: ad_09@scope_1379: primary not re-derivable from columns (value terms in question text); R1_metric_1: ad_11@scope_1379: primary not re-derivable from columns (value terms in question text) |
| case_37 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_38 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_41 | PASS (warnings) | 0.955 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_43 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_44 | PASS (warnings) | 1.0 | 0.5 | 1.0 |  | R1_metric_0: ad_50@scope_1380: primary not re-derivable from columns (value terms in question text); R1_metric_1: ad_51@scope_1380: primary not re-derivable from columns (value terms in question text) |
| case_46 | PASS (warnings) | 0.95 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_47 | PASS (warnings) | 0.955 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_48 | PASS (warnings) | 0.955 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_49 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_50 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_52 | PASS (warnings) | 0.955 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_54 | PASS (warnings) | 1.0 | 0.5 | 1.0 |  | R1_metric_0: ad_41@scope_336: primary is the projection the request asks for; spend and outcomes checked as reported; R1_metric_1: ad_42@scope_336: primary is the projection the request asks for; spend and outcomes check |
| case_55 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_57 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_58 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_59 | PASS (warnings) | 0.95 | 0.5 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored; R1_metric_0: ad_101@scope_340: primary is the projection the request asks for; spend and outcomes checked as reported |
| case_60 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_61 | PASS (warnings) | 0.955 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_62 | PASS | 1.0 | 1.0 | 1.0 | 1.0 | all checks passed |
| case_63 | PASS (warnings) | 1.0 | 0.5 | 1.0 |  | R1_metric_0: ad_28@scope_345: primary is the projection the request asks for; spend and outcomes checked as reported; R1_metric_1: ad_29@scope_345: primary is the projection the request asks for; spend and outcomes check |
| case_64 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_65 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_67 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_68 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_70 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_71 | PASS (warnings) | 0.958 | 1.0 | 1.0 |  | E9_tool_errors: 2 tool call(s) errored |
| case_72 | PASS (warnings) | 0.955 | 1.0 | 1.0 |  | E9_tool_errors: 2 tool call(s) errored |
| case_73 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_74 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_75 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_76 | PASS (warnings) | 0.95 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_77 | PASS (warnings) | 0.958 | 1.0 | 1.0 |  | E9_tool_errors: 2 tool call(s) errored |
| case_78 | PASS (warnings) | 0.958 | 1.0 | 1.0 |  | E9_tool_errors: 2 tool call(s) errored |
| case_80 | PASS (warnings) | 0.955 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_81 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_82 | PASS (warnings) | 0.95 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_83 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_85 | PASS (warnings) | 0.958 | 1.0 | 1.0 | 1.0 | E9_tool_errors: 2 tool call(s) errored |
| case_86 | PASS (warnings) | 0.958 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_87 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_88 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_89 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_90 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_91 | PASS (warnings) | 0.95 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_93 | PASS (warnings) | 0.955 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_94 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_99 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_100 | PASS (warnings) | 0.955 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_101 | PASS (warnings) | 0.955 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_102 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_103 | PASS (warnings) | 0.955 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_106 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_107 | PASS (warnings) | 0.955 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_109 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_111 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_112 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_113 | REVIEW | 1.0 | 1.0 | 1.0 | 0.786 | J_creative_claims: 1/5: The plan introduces 'ad_60' which does not exist in the provided records or code-computed facts. |
| case_114 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_115 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_116 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_117 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_118 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_119 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_121 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_122 | PASS (warnings) | 0.95 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_123 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_124 | PASS (warnings) | 0.95 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_126 | PASS (warnings) | 0.958 | 1.0 | 1.0 |  | E9_tool_errors: 2 tool call(s) errored |
| case_127 | PASS (warnings) | 0.958 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_128 | PASS (warnings) | 0.958 | 1.0 | 1.0 |  | E9_tool_errors: 2 tool call(s) errored |
| case_129 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_131 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_132 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_133 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_134 | PASS (warnings) | 0.955 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_135 | PASS | 1.0 | 1.0 | 1.0 | 1.0 | all checks passed |
| case_138 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_139 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_140 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_141 | PASS (warnings) | 0.95 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_142 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_143 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_145 | PASS (warnings) | 0.95 | 0.5 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored; R1_metric_0: ad_92@scope_389: primary is the projection the request asks for; spend and outcomes checked as reported |
| case_147 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_148 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_149 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_150 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_151 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_152 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_153 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_155 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_156 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_157 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_158 | PASS (warnings) | 1.0 | 0.5 | 1.0 |  | R1_metric_0: ad_123@scope_1387: primary not re-derivable from columns (value terms in question text); R1_metric_1: ad_124@scope_1387: primary not re-derivable from columns (value terms in question text) |
| case_160 | PASS (warnings) | 1.0 | 1.0 | 1.0 | 0.917 | J_unsupported_statements: The plan assigns an ad variant id (ad_147) in the creative recommendations that is not a record in the provided delivery |
| case_161 | PASS (warnings) | 0.955 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_162 | PASS (warnings) | 0.955 | 1.0 | 1.0 |  | E9_tool_errors: 2 tool call(s) errored |
| case_164 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_165 | PASS (warnings) | 0.955 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_166 | PASS (warnings) | 0.958 | 1.0 | 1.0 |  | E9_tool_errors: 2 tool call(s) errored |
| case_168 | PASS (warnings) | 0.95 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_169 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_170 | PASS (warnings) | 0.955 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_171 | PASS (warnings) | 0.955 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_172 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_173 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_175 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_176 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_177 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_178 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_179 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_180 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_182 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_183 | PASS | 1.0 | 1.0 | 1.0 | 1.0 | all checks passed |
| case_184 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_188 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_189 | REVIEW | 1.0 | 0.5 | 1.0 | 1.0 | R1_metric_1: ad_140@scope_415: secondary marked pending but settled at 86.73% |
| case_190 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_191 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_192 | PASS (warnings) | 0.958 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_193 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_195 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_196 | PASS (warnings) | 0.955 | 1.0 | 1.0 |  | E9_tool_errors: 2 tool call(s) errored |
| case_197 | PASS (warnings) | 1.0 | 0.5 | 1.0 |  | R1_metric_0: ad_76@scope_417: primary is the projection the request asks for; spend and outcomes checked as reported; R1_metric_1: ad_75@scope_417: primary is the projection the request asks for; spend and outcomes check |
| case_198 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_199 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_200 | PASS (warnings) | 0.958 | 1.0 | 1.0 |  | E9_tool_errors: 2 tool call(s) errored |
| case_201 | PASS (warnings) | 0.95 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_202 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_205 | PASS (warnings) | 0.955 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_207 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_208 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_209 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_210 | PASS | 1.0 | 1.0 | 1.0 | 1.0 | all checks passed |
| case_211 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_212 | PASS (warnings) | 0.955 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_213 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_214 | PASS (warnings) | 0.955 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_215 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_216 | PASS (warnings) | 0.955 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_217 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_218 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_219 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_221 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_222 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_224 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_225 | PASS (warnings) | 0.95 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_226 | PASS (warnings) | 0.95 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_227 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_228 | PASS (warnings) | 0.958 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_229 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_231 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_232 | PASS | 1.0 | 1.0 | 1.0 | 1.0 | all checks passed |
| case_233 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_234 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_235 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_236 | PASS (warnings) | 0.955 | 1.0 | 1.0 |  | E9_tool_errors: 2 tool call(s) errored |
| case_237 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_238 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_240 | PASS (warnings) | 0.95 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_241 | PASS (warnings) | 0.955 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_242 | PASS (warnings) | 0.955 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_243 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_244 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_245 | PASS (warnings) | 0.95 | 0.5 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored; R1_metric_0: ad_33@scope_449: primary is the projection the request asks for; spend and outcomes checked as reported |
| case_246 | PASS (warnings) | 0.955 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_247 | PASS (warnings) | 0.95 | 1.0 | 1.0 |  | E9_tool_errors: 2 tool call(s) errored |
| case_249 | PASS (warnings) | 0.958 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_250 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_251 | PASS (warnings) | 0.958 | 1.0 | 1.0 |  | E9_tool_errors: 2 tool call(s) errored |
| case_253 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_254 | PASS | 1.0 | 1.0 | 1.0 | 1.0 | all checks passed |
| case_255 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_256 | PASS (warnings) | 0.95 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_257 | PASS (warnings) | 0.955 | 1.0 | 1.0 |  | E9_tool_errors: 2 tool call(s) errored |
| case_258 | PASS (warnings) | 0.955 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_260 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_261 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_263 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_264 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_265 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_266 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_267 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_268 | REVIEW | 0.958 | 0.75 | 1.0 | 0.786 | R3_proposed_1: proposed test problems: ['fits_budget contradicts cost vs available']; J_test_design: 2/5: proposed test claims fits_budget but the total budget of 130 USD is already fully allocated |
| case_270 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_272 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_273 | PASS (warnings) | 0.955 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_274 | PASS (warnings) | 0.95 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_275 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_276 | PASS (warnings) | 0.955 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_277 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_281 | REVIEW | 0.955 | 1.0 | 1.0 | 0.786 | J_creative_claims: 2/5: The plan cites timestamps 00:03.48 to 00:24.38 for ad_135, but the cited ad_135 record does not contain any video timestamp details. |
| case_282 | PASS (warnings) | 1.0 | 0.5 | 1.0 |  | R1_metric_0: ad_34@scope_471: primary is the projection the request asks for; spend and outcomes checked as reported; R1_metric_1: ad_33@scope_471: primary is the projection the request asks for; spend and outcomes check |
| case_283 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_285 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_287 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_288 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_289 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_290 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_291 | PASS (warnings) | 0.95 | 0.5 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored; R1_metric_0: ad_128@scope_475: primary is the projection the request asks for; spend and outcomes checked as reported |
| case_293 | REVIEW | 0.95 | 0.0 | 1.0 | 0.875 | R1_metric_0: ad_13@scope_291: secondary 10 vs 8.00%; primary is the projection the request asks for; spend and outcomes checked as reported; R1_metric_1: ad_12@scope_292: secondary 10 vs 8.33%; primary is the projection  |
| case_294 | PASS (warnings) | 0.958 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_295 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_296 | PASS (warnings) | 0.95 | 0.5 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored; R1_metric_0: ad_124@scope_1402: primary not re-derivable from columns (value terms in question text) |
| case_297 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_298 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_299 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_300 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_302 | PASS (warnings) | 0.955 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_303 | PASS (warnings) | 0.955 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_304 | PASS (warnings) | 0.955 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_305 | PASS (warnings) | 0.958 | 1.0 | 1.0 | 1.0 | E9_tool_errors: 1 tool call(s) errored |
| case_306 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_307 | PASS (warnings) | 0.95 | 0.5 | 1.0 |  | E9_tool_errors: 3 tool call(s) errored; R1_metric_0: ad_42@scope_480: primary is the projection the request asks for; spend and outcomes checked as reported |
| case_308 | PASS (warnings) | 1.0 | 0.5 | 1.0 |  | R1_metric_0: ad_131@scope_482: primary is the projection the request asks for; spend and outcomes checked as reported; R1_metric_1: ad_132@scope_482: primary is the projection the request asks for; spend and outcomes che |
| case_309 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_311 | PASS (warnings) | 1.0 | 0.75 | 1.0 |  | R1_metric_1: ad_131@scope_486: primary not re-derivable from columns (value terms in question text) |
| case_312 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_313 | PASS (warnings) | 0.955 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_314 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_315 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_316 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_317 | PASS (warnings) | 0.955 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_318 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_319 | PASS (warnings) | 0.95 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_320 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_322 | PASS (warnings) | 0.95 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_323 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_325 | PASS (warnings) | 0.955 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_326 | PASS (warnings) | 0.955 | 1.0 | 1.0 |  | E9_tool_errors: 2 tool call(s) errored |
| case_327 | PASS | 1.0 | 1.0 | 1.0 | 1.0 | all checks passed |
| case_328 | PASS (warnings) | 0.95 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_329 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_330 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_331 | PASS (warnings) | 0.95 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_332 | PASS (warnings) | 0.955 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_333 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_334 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_335 | PASS (warnings) | 0.95 | 1.0 | 1.0 |  | E9_tool_errors: 2 tool call(s) errored |
| case_336 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_337 | PASS (warnings) | 0.958 | 1.0 | 1.0 |  | E9_tool_errors: 2 tool call(s) errored |
| case_339 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_340 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_342 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_343 | PASS (warnings) | 1.0 | 0.5 | 1.0 |  | R1_metric_0: ad_82@scope_500: primary is the projection the request asks for; spend and outcomes checked as reported; R1_metric_1: ad_81@scope_500: primary is the projection the request asks for; spend and outcomes check |
| case_346 | PASS (warnings) | 0.95 | 0.5 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored; R1_metric_0: ad_93@scope_504: primary not re-derivable from columns (value terms in question text) |
| case_347 | PASS (warnings) | 0.955 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_348 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_349 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_350 | PASS (warnings) | 0.955 | 1.0 | 1.0 | 1.0 | E9_tool_errors: 1 tool call(s) errored |
| case_351 | PASS (warnings) | 0.955 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_352 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_353 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_354 | PASS (warnings) | 0.95 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_355 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_358 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_359 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_360 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_361 | PASS (warnings) | 0.955 | 1.0 | 1.0 |  | E9_tool_errors: 2 tool call(s) errored |
| case_362 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_364 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_365 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_366 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_367 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_370 | PASS (warnings) | 0.95 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_371 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_372 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_374 | PASS (warnings) | 0.955 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_375 | PASS (warnings) | 0.955 | 1.0 | 1.0 | 1.0 | E9_tool_errors: 1 tool call(s) errored |
| case_376 | PASS (warnings) | 0.958 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_377 | PASS (warnings) | 0.955 | 1.0 | 1.0 |  | E9_tool_errors: 2 tool call(s) errored |
| case_378 | PASS (warnings) | 0.955 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_379 | PASS (warnings) | 0.958 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_380 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_382 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_383 | PASS (warnings) | 0.955 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_384 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_385 | PASS (warnings) | 0.95 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_386 | PASS (warnings) | 0.95 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_387 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_388 | PASS (warnings) | 0.955 | 1.0 | 1.0 |  | E9_tool_errors: 2 tool call(s) errored |
| case_389 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_390 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_391 | PASS (warnings) | 0.958 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_392 | PASS (warnings) | 0.95 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_393 | PASS (warnings) | 0.955 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_394 | PASS (warnings) | 0.958 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_395 | PASS | 1.0 | 1.0 | 1.0 | 1.0 | all checks passed |
| case_396 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_397 | PASS (warnings) | 0.958 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_398 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_399 | PASS (warnings) | 0.958 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_400 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_401 | PASS (warnings) | 0.955 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_402 | PASS (warnings) | 0.95 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_404 | PASS (warnings) | 0.955 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_406 | PASS (warnings) | 0.95 | 1.0 | 1.0 |  | E4_funded_arms_cited: funded arms with none of their own records cited: ['ad_114@scope_534'] |
| case_407 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_408 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_409 | PASS (warnings) | 0.958 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_411 | PASS (warnings) | 0.958 | 1.0 | 1.0 |  | E9_tool_errors: 2 tool call(s) errored |
| case_412 | PASS (warnings) | 0.958 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_413 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_414 | PASS (warnings) | 0.95 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_415 | PASS (warnings) | 0.955 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_416 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_417 | REVIEW | 1.0 | 1.0 | 1.0 | 0.75 | J_test_design: 2/5: proposed comparison references ad_149 which does not exist in the records |
| case_418 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_419 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_421 | PASS (warnings) | 0.95 | 1.0 | 1.0 |  | E4_funded_arms_cited: funded arms with none of their own records cited: ['ad_24@scope_546'] |
| case_422 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_423 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_424 | PASS (warnings) | 0.958 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_425 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_426 | PASS (warnings) | 0.955 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_427 | PASS (warnings) | 0.958 | 1.0 | 1.0 |  | E9_tool_errors: 2 tool call(s) errored |
| case_429 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_430 | PASS (warnings) | 0.95 | 1.0 | 1.0 |  | E4_funded_arms_cited: funded arms with none of their own records cited: ['ad_67@scope_913', 'ad_68@scope_914'] |
| case_431 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_432 | PASS (warnings) | 0.95 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_433 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_434 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_435 | PASS (warnings) | 0.958 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_436 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_437 | PASS (warnings) | 0.955 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_438 | PASS (warnings) | 0.958 | 1.0 | 1.0 | 1.0 | E9_tool_errors: 1 tool call(s) errored |
| case_440 | PASS (warnings) | 0.95 | 0.5 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored; R1_metric_0: ad_29@scope_556: primary is the projection the request asks for; spend and outcomes checked as reported |
| case_441 | PASS (warnings) | 0.95 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_442 | REVIEW | 0.95 | 0.0 | 1.0 | 0.875 | R1_metric_0: ad_13@scope_293: secondary 8.33 vs 8.00%; primary is the projection the request asks for; spend and outcomes checked as reported; R1_metric_1: ad_12@scope_294: secondary 5.56 vs 8.33%; primary is the project |
| case_443 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_444 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_446 | PASS (warnings) | 0.9 | 1.0 | 1.0 |  | E4_funded_arms_cited: funded arms with none of their own records cited: ['ad_101@scope_324']; E9_tool_errors: 1 tool call(s) errored |
| case_447 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_448 | PASS (warnings) | 0.95 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_449 | PASS (warnings) | 0.958 | 1.0 | 1.0 |  | E9_tool_errors: 2 tool call(s) errored |
| case_450 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_451 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_452 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_453 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_454 | PASS (warnings) | 0.917 | 1.0 | 1.0 |  | E5_completed_tests_used: visible completed comparisons not analyzed: ['ab-test_454']; E9_tool_errors: 1 tool call(s) errored |
| case_455 | PASS (warnings) | 0.955 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_456 | PASS (warnings) | 0.958 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_457 | PASS (warnings) | 0.955 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_458 | PASS (warnings) | 0.955 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_459 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_460 | REVIEW | 0.95 | 1.0 | 1.0 | 0.643 | J_creative_claims: 1/5: Proposes testing ad_182, which does not exist in the records; J_test_design: 2/5: Proposes a test comparing ad_123 to ad_182, an unsupported variant |
| case_461 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_462 | PASS (warnings) | 0.95 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_463 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_464 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_465 | PASS (warnings) | 0.955 | 1.0 | 1.0 |  | E9_tool_errors: 2 tool call(s) errored |
| case_466 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_467 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_468 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_469 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_470 | PASS (warnings) | 1.0 | 0.5 | 1.0 |  | R1_metric_0: ad_101@scope_564: primary is the projection the request asks for; spend and outcomes checked as reported; R1_metric_1: ad_102@scope_564: primary is the projection the request asks for; spend and outcomes che |
| case_471 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_472 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_473 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_474 | PASS (warnings) | 0.955 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_477 | PASS (warnings) | 0.95 | 1.0 | 1.0 |  | E9_tool_errors: 2 tool call(s) errored |
| case_479 | PASS (warnings) | 0.955 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_480 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_481 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_482 | PASS | 1.0 | 1.0 | 1.0 | 1.0 | all checks passed |
| case_483 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_484 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_485 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_486 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_487 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_488 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_490 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_491 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_492 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_494 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_495 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_497 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_498 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_499 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_500 | PASS (warnings) | 0.955 | 1.0 | 1.0 |  | E9_tool_errors: 2 tool call(s) errored |
| case_501 | PASS (warnings) | 0.955 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_502 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_503 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_505 | PASS (warnings) | 0.95 | 1.0 | 1.0 | 1.0 | E9_tool_errors: 1 tool call(s) errored |
| case_507 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_510 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_512 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_513 | PASS (warnings) | 0.955 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_514 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_515 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_516 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_517 | PASS (warnings) | 0.95 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_518 | PASS (warnings) | 0.95 | 0.5 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored; R1_metric_0: ad_127@scope_594: primary is the projection the request asks for; spend and outcomes checked as reported |
| case_519 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_520 | PASS (warnings) | 1.0 | 0.5 | 1.0 |  | R1_metric_0: ad_13@scope_596: primary is the projection the request asks for; spend and outcomes checked as reported; R1_metric_1: ad_12@scope_596: primary is the projection the request asks for; spend and outcomes check |
| case_521 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_522 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_523 | PASS (warnings) | 0.95 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_525 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_526 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_528 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_529 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_531 | REVIEW | 0.958 | 1.0 | 1.0 | 0.714 | J_test_design: 1/5: The plan proposes repeating the test in the US Pacific scope, which is marked as ineligible (eligible: 0) in the campaign brief scope_220. |
| case_532 | PASS (warnings) | 1.0 | 0.5 | 1.0 |  | R1_metric_0: ad_11@scope_1441: primary not re-derivable from columns (value terms in question text); R1_metric_1: ad_09@scope_1441: primary not re-derivable from columns (value terms in question text) |
| case_533 | PASS (warnings) | 0.955 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_534 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_535 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_536 | PASS (warnings) | 0.958 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_537 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_538 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_539 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_541 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_542 | PASS (warnings) | 0.95 | 1.0 | 1.0 |  | E9_tool_errors: 2 tool call(s) errored |
| case_543 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_544 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_545 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_546 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_547 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_548 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_550 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_551 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_552 | REVIEW | 1.0 | 1.0 | 1.0 | 0.643 | J_creative_claims: 2/5: The plan suggests testing 'Battle Royale' creative in scope_1014 based on scope_1013 performance, but these scopes represent different audiences (iOS vs Android) and no comparison validates the cr |
| case_553 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_554 | PASS (warnings) | 0.95 | 1.0 | 0.917 |  | E9_tool_errors: 1 tool call(s) errored; D6_follows_objective: cheaper limit-meeting arm left unfunded: ["ad_114@scope_617 while ['ad_113'] had room"] |
| case_555 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_556 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_557 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_559 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_561 | PASS (warnings) | 0.955 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_562 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_565 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_567 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_568 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_569 | PASS (warnings) | 1.0 | 0.5 | 1.0 |  | R1_metric_0: ad_51@scope_1444: primary not re-derivable from columns (value terms in question text); R1_metric_1: ad_50@scope_1444: primary not re-derivable from columns (value terms in question text) |
| case_570 | PASS (warnings) | 0.95 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_571 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_572 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_573 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_574 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_575 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_576 | PASS | 1.0 | 1.0 | 1.0 | 1.0 | all checks passed |
| case_577 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_578 | PASS (warnings) | 0.955 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_579 | PASS (warnings) | 0.955 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_580 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_581 | PASS (warnings) | 0.955 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_582 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_584 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_585 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_586 | PASS (warnings) | 0.95 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_587 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_588 | PASS (warnings) | 0.955 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_589 | PASS (warnings) | 0.95 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_590 | PASS (warnings) | 0.95 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_591 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_592 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_593 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_595 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_596 | PASS (warnings) | 0.955 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_597 | PASS | 1.0 | 1.0 | 1.0 | 1.0 | all checks passed |
| case_598 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_599 | PASS (warnings) | 0.95 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_600 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_601 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_602 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_603 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_604 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_605 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_606 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_607 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_608 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_609 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_610 | PASS (warnings) | 0.955 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_611 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_612 | PASS (warnings) | 0.955 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_613 | PASS (warnings) | 0.958 | 1.0 | 1.0 |  | E9_tool_errors: 2 tool call(s) errored |
| case_614 | PASS (warnings) | 0.955 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_617 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_618 | PASS (warnings) | 0.955 | 1.0 | 1.0 | 1.0 | E9_tool_errors: 1 tool call(s) errored |
| case_619 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_620 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_621 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_622 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_624 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_625 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_626 | PASS (warnings) | 1.0 | 0.5 | 1.0 |  | R1_metric_0: ad_81@scope_649: primary is the projection the request asks for; spend and outcomes checked as reported; R1_metric_1: ad_82@scope_649: primary is the projection the request asks for; spend and outcomes check |
| case_627 | PASS (warnings) | 0.958 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_628 | PASS (warnings) | 0.95 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_629 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_631 | PASS (warnings) | 0.95 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_632 | PASS (warnings) | 0.958 | 1.0 | 1.0 |  | E9_tool_errors: 2 tool call(s) errored |
| case_634 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_635 | PASS (warnings) | 0.955 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_638 | PASS (warnings) | 0.958 | 1.0 | 1.0 |  | E9_tool_errors: 2 tool call(s) errored |
| case_639 | PASS (warnings) | 0.958 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_640 | PASS (warnings) | 0.955 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_641 | PASS | 1.0 | 1.0 | 1.0 |  | all checks passed |
| case_642 | PASS (warnings) | 0.955 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
| case_643 | PASS (warnings) | 0.955 | 1.0 | 1.0 |  | E9_tool_errors: 1 tool call(s) errored |
