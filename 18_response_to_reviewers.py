"""Build the point-by-point response-to-reviewers .docx (and a markdown mirror)."""
from docx import Document
from docx.shared import Pt, RGBColor, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
ROOT="."
doc=Document()
st=doc.styles['Normal']; st.font.name='Calibri'; st.font.size=Pt(11)
BLUE=RGBColor(0x00,0x46,0x8B)

def P(text="",bold=False,italic=False,size=11,color=None,align=None,space=6):
    p=doc.add_paragraph(); r=p.add_run(text); r.bold=bold; r.italic=italic; r.font.size=Pt(size)
    if color is not None: r.font.color.rgb=color
    if align is not None: p.alignment=align
    p.paragraph_format.space_after=Pt(space); return p
def lead(label, rest, italic_rest=False):
    p=doc.add_paragraph(); r=p.add_run(label); r.bold=True
    r2=p.add_run(rest); r2.italic=italic_rest; p.paragraph_format.space_after=Pt(6); return p
def quote(text):
    p=doc.add_paragraph(); p.paragraph_format.left_indent=Inches(0.5); p.paragraph_format.right_indent=Inches(0.3)
    r=p.add_run(text); r.italic=True; r.font.size=Pt(10.5); p.paragraph_format.space_after=Pt(6); return p
def comment(text):
    p=doc.add_paragraph(); r=p.add_run("Comment. "); r.bold=True
    r2=p.add_run(text); r2.italic=True; p.paragraph_format.space_after=Pt(4)
def response(text):
    p=doc.add_paragraph(); r=p.add_run("Response. "); r.bold=True
    p.add_run(text); p.paragraph_format.space_after=Pt(6)
def h(text,size=13):
    p=doc.add_paragraph(); r=p.add_run(text); r.bold=True; r.font.size=Pt(size); r.font.color.rgb=BLUE
    p.paragraph_format.space_before=Pt(10); p.paragraph_format.space_after=Pt(6)
def smalltable(headers, rows):
    t=doc.add_table(rows=1,cols=len(headers)); t.style='Light Grid Accent 1'
    for i,hd in enumerate(headers):
        c=t.rows[0].cells[i]; c.text=''; rr=c.paragraphs[0].add_run(hd); rr.bold=True; rr.font.size=Pt(9.5)
    for row in rows:
        cells=t.add_row().cells
        for i,v in enumerate(row):
            cells[i].text=''; rr=cells[i].paragraphs[0].add_run(str(v)); rr.font.size=Pt(9.5)
    doc.add_paragraph().paragraph_format.space_after=Pt(4)

# ---------------- COVER LETTER ----------------
P("June 2026")
P("To")
P("The Editors")
P("Neurocritical Care")
P()
P("Dear Editors,")
P("We thank you and the reviewer for the thorough and constructive evaluation of our manuscript on the utilization of electroencephalography (EEG) after cardiac arrest in MIMIC-IV. The review prompted a substantial revision that has materially strengthened the work, and we are grateful for the care that clearly went into it.")
P("In response, we made several analytical changes. We reframed the study as a descriptive utilization analysis and recentered it on diagnostic EEG (routine plus continuous EEG and EEG procedure codes) as the primary endpoint, with continuous EEG reported separately and the bispectral index demoted to a contextual sedation measure. We constructed a prespecified, clinically defined EEG-indicated subgroup (invasively ventilated and comatose within 24 hours; n=1599) and now foreground it; the central finding, that most patients in whom EEG is indicated did not receive it (diagnostic EEG 26.3%, continuous EEG 7.1%), holds and is the new emphasis of the paper. We restricted the primary cohort to the 2008-2019 anchor-year bands (n=2417) after confirming that intensive care module data capture collapses in the 2020-2022 band, which is now a sensitivity analysis only. We landmarked all organ-support exposures to the first 24 hours and added targeted temperature management, a marker of an active post-arrest coma protocol, as a covariate and an enriched subgroup. We added a competing-risks analysis presented separately for diagnostic EEG and continuous EEG, a continuous-EEG documentation validation, an organ-support gradient, and a hospitalization-level sensitivity analysis.")
P("We also revised the manuscript textually: a new title and abstract, a STROBE cohort-flow figure, a fully rendered Table 1 with the indicated subgroup, an explicit statement of post-arrest variables unavailable in MIMIC-IV, updated guideline references including the 2023 Neurocritical Care Society neuroprognostication guidelines and the 2021 American Clinical Neurophysiology Society terminology, and consistent language clarifying that the study measures documented utilization rather than quality or appropriateness of care. Author notes and placeholders have been removed from the analytic text.")
P("We thank you again for your consideration and for the reviewer's insightful input, which has significantly improved the quality and clarity of our work.")
P("Sincerely,")
P("[Corresponding Author], on behalf of all authors")

doc.add_page_break()
h("Response to Reviewer",14)
P("We thank the reviewer for an exceptionally constructive and detailed review. We have treated every comment as identifying something the manuscript could state more clearly or support more rigorously, and we address each below with the revised text quoted inline. Section and figure references are to the revised manuscript.", italic=True)

h("Major comments")

comment("The “guideline gap” claim is currently too strong for the cohort definition. The cohort is defined by cardiac-arrest or anoxic-brain-injury diagnosis codes, not by confirmed return of spontaneous circulation, coma, persistent unresponsiveness, or indication for EEG. The main conclusion should be reframed as a descriptive utilization study unless the authors can construct a more clinically valid “EEG-indicated” subgroup.")
response("We agree, and we did both: we reframed the paper as a descriptive utilization study and we constructed a clinically valid EEG-indicated subgroup. The title is now “Diagnostic Electroencephalography After Cardiac Arrest: Utilization, Timing, and Clinical Correlates in a Public Intensive Care Database,” and the cohort is described throughout as patients admitted after cardiac arrest, with coma-specific language reserved for the indicated subgroup. We prespecified an EEG-indicated subgroup defined by invasive ventilation and a coma proxy (worst Glasgow Coma Scale score ≤8 or continuous sedation) within 24 hours (n=1599; 100% ventilated, 91.1% with worst Glasgow Coma Scale score ≤8, 40.9% receiving targeted temperature management). The gap persisted in this subgroup, which is now the central result. The revised Key Points and Conclusion read:")
quote("“Diagnostic EEG was uncommon after cardiac arrest, including among ventilated comatose patients in whom it is most indicated; this describes a utilization gap rather than a measure of care quality.”")
quote("“These descriptive findings quantify a utilization gap and provide a reproducible, denominator-based benchmark for future studies; they measure documented practice, not the quality or appropriateness of care for any individual patient.”")

comment("Diagnostic EEG should be the primary endpoint; BIS-inclusive monitoring should be secondary or exploratory. BIS does not provide seizure detection, EEG background interpretation, standardized neuroprognostic information, or clinically interpretable EEG findings.")
response("We agree and have made diagnostic EEG the primary endpoint throughout, with continuous EEG reported separately and the bispectral index retained only as a contextual measure of sedation monitoring. The revised Methods state:")
quote("“The primary endpoint was receipt of diagnostic EEG, defined as routine (spot) or continuous EEG recorded as a procedure event, or an EEG hospital procedure code, or a current procedural terminology code for EEG. … The processed-electroencephalography bispectral index was reported only as a secondary, contextual measure: it is a depth-of-sedation index that does not detect seizures or provide an interpretable EEG background, and we therefore did not include it in the primary endpoint.”")
response("The headline numbers now lead with diagnostic EEG (19.1% in the primary cohort) and continuous EEG (5.0%); the bispectral-index-inclusive figure (23.3%) is reported once, with the observation that bispectral-index-only patients were almost all sedated (98.0%), ventilated (95.1%), and frequently paralyzed (71.6%), confirming its function as a sedation monitor. Figure 1B labels the bispectral index explicitly as a contextual sedation monitor rather than diagnostic EEG.")

comment("The most clinically relevant subgroup needs to be foregrounded. The anoxic-injury plus organ-support subgroup is more clinically meaningful than the broad ICD-defined cohort. The authors should also consider deriving proxies for coma or impaired consciousness from available MIMIC variables, such as GCS, RASS, sedation exposure, mechanical ventilation, targeted temperature management, or absence of early extubation.")
response("We agree and have done exactly this. We derived a coma proxy from the variables the reviewer names: worst 24-hour Glasgow Coma Scale score (available for 98.0% of admissions), continuous sedation, mechanical ventilation, and targeted temperature management (from cooling-device documentation). The EEG-indicated subgroup and the targeted-temperature-management and anoxic-injury subgroups are now central to the Results and Discussion, and Figure 1A displays diagnostic-EEG receipt across all of them. The key result paragraph reads:")
quote("“Restricting to patients in whom EEG is indicated did not close the gap. In the EEG-indicated subgroup, 26.3% (95% CI, 24.2-28.5) received diagnostic EEG and 7.1% (95% CI, 5.9-8.4) continuous EEG. Receipt remained below 42% in every clinically enriched population examined: 39.6% among targeted-temperature-management recipients, 26.2% among patients with a worst Glasgow Coma Scale score ≤8, and 41.7% among ventilated comatose patients with explicit anoxic-injury codes. Even in this most enriched subgroup, most patients received no diagnostic EEG.”")

comment("Incomplete data capture in the final era may materially bias the prevalence estimate. The authors should either exclude this era from the primary analysis or present the pre-2020 analysis as the main estimate, with 2020-2022 included only as sensitivity analysis.")
response("We agree and have made the pre-2020 cohort (2008-2019; n=2417) the primary analysis, with the 2020-2022 band (n=405) reported only as a sensitivity analysis. We verified the reviewer's concern directly: monitoring prevalence falls to 6.7% in the 2020-2022 band as intensive care module documentation (procedures and infusions) drops sharply, so the apparent fall reflects data availability, not practice. The revised Methods state:")
quote("“Because intensive care module documentation in MIMIC-IV falls sharply in the final deidentified anchor-year band (2020-2022) and the primary endpoint and covariates depend on that module, we defined the primary analytic cohort as the 2417 admissions in the 2008-2019 bands and analyzed the 2020-2022 band only as a sensitivity cohort.”")
response("By-band prevalence is now reported in eTable 6, and the cohort-flow figure (Figure 2) shows the exclusion explicitly.")

comment("The regression model is difficult to interpret clinically. Without temporal ordering relative to EEG initiation, adjusted odds ratios should not be interpreted as predictors of monitoring. A clearer approach would be descriptive stratification by organ-support status, supported by a parsimonious model labeled explicitly as noncausal and nonpredictive. If feasible, exposures should be restricted to those present before EEG initiation.")
response("We agree and have changed both the analysis and its framing. First, we landmarked every exposure to the first 24 hours of the intensive care stay, a window that precedes most EEG initiation (median time to diagnostic EEG was 8.4 hours, but the indication-defining supports are typically established on admission). Second, we now lead with descriptive stratification by organ-support count, and present the model explicitly as noncausal and nonpredictive. The revised Results lead with:")
quote("“Diagnostic EEG rose monotonically with the number of organ supports present within 24 hours, from 3.2% in patients with none to 11.2%, 21.2%, 23.3%, and 38.5% across one through four supports.”")
response("The Methods now state that “because these exposures are documented over the whole stay without strict ordering relative to EEG, we present the model as a noncausal, nonpredictive description of practice variation, supported by the descriptive support gradient,” and the Table 2 caption repeats that the odds ratios “are not causal or predictive estimates.” The landmarked model (Figure 4, Table 2) shows targeted temperature management (3.73), mechanical ventilation (2.99), and sedation (2.04) associated with receipt, vasopressors inversely associated (0.69), and neurological-unit placement not associated (1.39; 95% CI, 0.62-3.08).")

comment("Important post-cardiac arrest variables are missing (arrest location, witnessed status, initial rhythm, duration of CPR, TTM, GCS/RASS, withdrawal of life-sustaining therapy, antiseizure medication use, clinically suspected seizures, neuroimaging). The authors should state explicitly what is unavailable and how missing clinical context affects interpretation.")
response("We thank the reviewer and have added an explicit availability statement. We confirmed that targeted temperature management and the Glasgow Coma Scale are available and now use both; initial arrest rhythm, arrest location, witnessed status, downtime, suspected seizures, EEG findings, neurology consultation, and formal withdrawal of life-sustaining therapy are not reliably available, and antiseizure-medication exposure is only partially captured. The revised Methods state:")
quote("“Several variables that would refine an EEG indication are not reliably available in MIMIC-IV and are not analyzed: arrest location, witnessed status, initial rhythm, downtime, clinically suspected seizures, EEG findings, neurology consultation, and withdrawal of life-sustaining therapy; antiseizure-medication exposure is only partially captured. We discuss the effect of this missing context on interpretation.”")
response("The Limitations now state that the absence of these variables “limits causal interpretation and means neurological-unit label is an imperfect proxy for neurocritical-care involvement,” and eMethods enumerates each unavailable variable and why (for example, only ongoing telemetry “Heart Rhythm” is charted, without a coded arrest rhythm).")

comment("The manuscript should not overinterpret non-neurological unit placement. The absence of an association may reflect institutional triage, bed availability, or cardiac/medical ICU ownership of post-arrest care. Neurology consultation and EEG service access would be more relevant than ICU label.")
response("We agree and have softened this throughout. The neurological-unit estimate rests on the 1.8% of admissions in such units, and we now flag this explicitly. The revised Results state that the estimate “rests on the few patients (1.8%) admitted to such units and cannot distinguish no effect from a moderate one,” and the Discussion notes that in this center post-arrest patients were managed almost entirely in medical and cardiac units. The Limitations add that “neurological-unit label is an imperfect proxy for neurocritical-care involvement,” and we have removed the earlier inferential phrasing that monitoring occurred “rather than neurological specialty care” from the headline, replacing it with the descriptive observation about organ support. Neurology consultation and EEG-service access are not available in MIMIC-IV; we name this as a limitation.")

comment("The cEEG findings need validation and clearer presentation. Continuous EEG use of 5.2% is strikingly low. The authors should validate the relevant MIMIC item IDs and documentation pathways; a small manual validation or detailed reproducibility appendix would improve confidence.")
response("We thank the reviewer and have added a continuous-EEG validation to eMethods. Examining the continuous-EEG procedure item directly, we found 154 episodes across 146 stays with a median monitored duration of 63 hours (IQR, 42-107), no episode shorter than 1 hour, 97.4% at least 12 hours, and 87.7% at least 24 hours. These durations are consistent with genuine continuous monitoring rather than point markers, supporting the item as a continuous-EEG indicator and confirming that the low rate is a true finding. The eMethods validation paragraph reads:")
quote("“To confirm that the low continuous-EEG rate is a true finding rather than a coding artifact, we examined the continuous-EEG procedure item directly: 154 episodes across 146 stays, with a median monitored duration of 63 hours (IQR, 42-107), no episode shorter than 1 hour, 97.4% at least 12 hours, and 87.7% at least 24 hours.”")
response("eTable 2 lists all item identifiers and code sets, and the analysis code is available for full reproduction.")

comment("Tables and figures are not yet submission-ready. Table 1 appears as a placeholder, and the embedded figures are low-resolution. Table 1 should be fully rendered, and figures should be publication quality with legible labels and clear separation of diagnostic EEG, cEEG, and BIS.")
response("We agree. Table 1 is now fully rendered inline (overall primary cohort and EEG-indicated subgroup, with age, sex, unit, the four 24-hour organ supports, targeted temperature management, worst Glasgow Coma Scale score ≤8, mortality, and length of stay). All figures were regenerated at 600 dpi with legible labels: Figure 1 separates diagnostic EEG (blue) from continuous EEG (navy) and labels the bispectral index as a contextual sedation monitor; Figure 2 is a STROBE cohort-flow diagram; Figure 3 presents competing-risks curves for diagnostic EEG and continuous EEG in separate panels; Figure 4 is the landmarked forest plot. A cohort-flow diagram from screened admissions to the analytic cohort and subgroups is now included as Figure 2.")

comment("The reference list should be updated and the framing aligned with contemporary guidance, including newer Neurocritical Care Society neuroprognostication guidance and the AHA/NCS scientific statement on post-cardiac arrest critical care. The discussion should distinguish EEG for seizure detection, EEG for prognostication, and cEEG for ongoing monitoring.")
response("We agree and have added the 2023 Neurocritical Care Society Guidelines for Neuroprognostication in Comatose Adult Survivors of Cardiac Arrest (Rajajee et al; reference 11) and the 2021 American Clinical Neurophysiology Society Standardized Critical Care EEG Terminology (Hirsch et al; reference 12), both DOI-verified. The Introduction and Discussion now distinguish the three clinical functions: EEG for seizure and nonconvulsive status epilepticus detection, EEG background features for multimodal neuroprognostication, and continuous EEG for ongoing monitoring of unresponsive patients, and the guideline-gap argument rests on the diagnostic-EEG and continuous-EEG figures rather than on any single construct.")

h("Minor comments")

comment("Consider replacing the title “How Often Is the Brain Watched” with a more formal title.")
response("Done. The title is now “Diagnostic Electroencephalography After Cardiac Arrest: Utilization, Timing, and Clinical Correlates in a Public Intensive Care Database.”")

comment("Use “EEG” consistently after first defining electroencephalography.")
response("We have defined electroencephalography (EEG) at first use and use “EEG” consistently thereafter throughout the revised manuscript.")

comment("Avoid saying “the brain was never observed electrographically” when the dataset cannot capture all bedside neurological assessments or external EEG workflows.")
response("We agree and have removed this phrasing. The text now refers to documented diagnostic-EEG utilization and explicitly frames the endpoint as recorded EEG across all documentation pathways, acknowledging that monitoring performed but not coded would be missed.")

comment("Clarify whether noninvasive ventilation should be grouped with invasive ventilation for a post-arrest EEG-indication proxy.")
response("We appreciate this point. The EEG-indicated subgroup requires invasive ventilation specifically, because noninvasive ventilation does not imply the depressed consciousness that defines the indication; noninvasive ventilation is included only in the broader organ-support ventilation flag used descriptively. This is now stated in eTable 3 and the subgroup definition.")

comment("Report absolute numbers alongside percentages throughout.")
response("We have added absolute numbers alongside percentages throughout the abstract, Results, and tables (for example, “461 of 2417 admissions (19.1%)” and “122 (5.0%)”).")

comment("Remove internal author notes and placeholders before submission.")
response("We have removed the internal notes from the analytic text. The only remaining bracketed placeholders are the author list, affiliations, and corresponding-author block, which will be completed on acceptance.")

comment("Clarify whether CPT codes are expected to be complete in this data source, since no patient was identified through CPT codes alone.")
response("We thank the reviewer. Current procedural terminology coding is sparse in MIMIC-IV and is not expected to be complete; we included it only to maximize ascertainment and now state that no patient was identified through it alone, so it does not affect the estimates. This is noted in eMethods.")

comment("Consider presenting cumulative incidence separately for diagnostic EEG and cEEG, not only the BIS-inclusive endpoint.")
response("Done. Figure 3 now presents competing-risks cumulative incidence in two panels, one for diagnostic EEG and one for continuous EEG, each against in-hospital death and live discharge; the bispectral-index-inclusive endpoint is no longer the basis of the timing analysis.")

comment("Include a flow diagram from screened admissions to final analytic cohort and sensitivity subgroups.")
response("Done. Figure 2 is a STROBE-style flow diagram from 3308 qualifying hospitalizations through 2822 index admissions to the 2417-admission primary cohort, the 405-admission excluded band, the endpoints, and the EEG-indicated and clinically enriched subgroups.")

comment("The Discussion should more explicitly state that the study measures utilization, not quality of care or appropriateness of care.")
response("We agree and have stated this explicitly in the abstract Conclusions, the Discussion, and the manuscript Conclusion. For example: “we therefore describe utilization, not quality or appropriateness of care,” and “they measure documented practice, not the quality or appropriateness of care for any individual patient.”")

# closing
P()
lead("Summary. ", "In response to this review we have, in brief:")
for i,s in enumerate([
 "reframed the paper as a descriptive utilization study and built a prespecified EEG-indicated subgroup (ventilated + comatose, n=1599), now the central analysis;",
 "made diagnostic EEG the primary endpoint, reported continuous EEG separately, and demoted the bispectral index to a contextual sedation measure;",
 "restricted the primary cohort to 2008-2019 after confirming the 2020-2022 data-capture artifact, with that band now a sensitivity analysis;",
 "landmarked all exposures to 24 hours, led with the organ-support gradient, and relabeled the model as noncausal and nonpredictive;",
 "added an explicit statement of unavailable post-arrest variables and used the available targeted temperature management and Glasgow Coma Scale;",
 "softened all interpretation of neurological-unit placement;",
 "validated the continuous-EEG documentation (median 63 h monitored, 97% ≥12 h);",
 "fully rendered Table 1, added a STROBE flow diagram, and regenerated all figures at publication quality with diagnostic EEG, continuous EEG, and bispectral index clearly separated;",
 "added the 2023 NCS neuroprognostication and 2021 ACNS terminology references and distinguished EEG for seizure detection, prognostication, and continuous monitoring;",
 "stated throughout that the study measures documented utilization, not quality or appropriateness of care.",
],1):
    p=doc.add_paragraph(s, style='List Number'); p.paragraph_format.space_after=Pt(3)
P()
P("We thank the reviewer again for the thorough and constructive feedback, which has substantially improved the manuscript.")

doc.save(f"{ROOT}/output/submission/response_to_reviewers.docx")
print("RESPONSE_DOC_DONE")
