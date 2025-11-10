import csv

def write_expected_files_csv():
    """Write all expected filenames for all weeks into one CSV file."""

    weeks = {
        '1': [
            'boilerplate.sh', 'CompileLatex.sh', 'ConcatenateTwoFiles.sh',
            'CountLines.sh', 'csvtospace.sh', 'FirstBiblio.bib', 'FirstExample.tex',
            'MyExampleScript.sh', 'tabtocsv.sh', 'tiff2png.sh', 'UnixPrac1.txt',
            'variables.sh'
        ],
        '2': [
            'align_seqs.py', 'align_seqs_better.py', 'align_seqs_fasta.py',
            'basic_csv.py', 'basic_io1.py', 'basic_io2.py', 'basic_io3.py',
            'boilerplate.py', 'cfexercises1.py', 'cfexercises2.py', 'control_flow.py',
            'debugme.py', 'dictionary.py', 'lc1.py', 'lc2.py', 'loops.py', 'oaks.py',
            'oaks_debugme.py', 'scope.py', 'sysargv.py', 'test_control_flow.py',
            'tuple.py', 'using_name.py'
        ],
        '3': [
            'apply1.R', 'apply2.R', 'ANOVA_Prac.R', 'basic_io.R', 'boilerplate.R',
            'break.R', 'browse.R', 'control_flow.R', 'DataWrang.R', 'DataWrangTidy.R',
            'ExpDesign.R', 'Ftests.R', 'get_TreeHeight.py', 'get_TreeHeight.R',
            'Girko.R', 'GPDD_Data.R', 'Interactions.R', 'MyGLM.R', 'MulExpl.R',
            'MyBars.R', 'MyModelSimp.R', 'next.R', 'plotLin.R', 'PP_Dists.R',
            'PP_Regress_loc.R', 'PP_Regress.R', 'preallocate.R', 'R_conditionals.R',
            'Regression.R', 'Ricker.R', 'run_get_TreeHeight.sh', 'sample.R',
            'SQLinR.R', 'TAutoCorr.R', 'TAutoCorr.tex', 'TreeHeight.R', 'try.R',
            'ttests.R', 'Vectorize1.py', 'Vectorize1.R', 'Vectorize2.py',
            'Vectorize2.R'
        ],
        '7': [
            'blackbirds.py', 'DrawFW.py', 'fmr.R', 'LV1.py', 'LV2.py', 'LV3.py',
            'LV4.py', 'Nets.R', 'Nets.py', 'profileme2.py', 'profileme.py', 're4.py',
            'regexs.py', 'run_fmr_R.py', 'run_LV.py', 'TestR.py', 'TestR.R',
            'timeitme.py', 'using_os.py'
        ]
    }

    with open('expected_files.csv', mode='w', newline='') as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow(['Week', 'Filename'])
        for week, files in weeks.items():
            for filename in files:
                writer.writerow([week, filename])

    print("✅ Wrote all expected filenames to expected_files.csv")

# Run directly (optional)
if __name__ == "__main__":
    write_expected_files_csv()
