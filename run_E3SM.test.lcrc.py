#!/usr/bin/env python3
#==================================================================================================
import sys, os, datetime
class clr:END,RED,GREEN,MAGENTA,CYAN = '\033[0m','\033[31m','\033[32m','\033[35m','\033[36m'
home = os.getenv('HOME')
generate, compare, verbose, debug_script = False, False, False, False
#==================================================================================================
#==================================================================================================
project = 'e3sm'

test_root = '/lcrc/group/e3sm/whannah/e3sm_scratch/tests'
base_root = f'{test_root}/baselines' # comment this out to use system baselines

# src_dir = os.getenv('HOME')+'/E3SM/E3SM_SRC0'; generate = True # generate baselines
# src_dir = os.getenv('HOME')+'/E3SM/E3SM_SRC2'; compare  = True # compare to baselines
# src_dir = os.getenv('HOME')+'/E3SM/E3SM_BASE'                  # just run tests, no comparison
# src_dir = os.getenv('HOME')+'/E3SM/E3SM_SRC3'                  # just run tests, no comparison
# src_dir = '/lcrc/group/e3sm/ac.whannah/scratch/chrys/tmp_e3sm_src'
src_dir = '/lcrc/group/e3sm/ac.whannah/scratch/chrys/tmp_e3sm_src'; generate = True
# src_dir = '/lcrc/group/e3sm/ac.whannah/scratch/chrys/tmp_e3sm_src'; compare  = True

baseline_branch_name = 'custom_baseline'
# baseline_branch_name = 'master'

verbose      = True      # print commands
debug_script = False      # do not submit test - for debugging this script

# tests = ['e3sm_mmf_integration']
# tests = ['e3sm_developer']
# tests = ['e3sm_atm_developer']
# tests = ['e3sm_atm_integration']
# tests = ['mmf_tmp']
# tests = ['e3sm_orodrag_developer']

# tests = [ 
        # 'SMS_Ln5_P3072x1.ne128pg2_ne128pg2.F2010-SCREAMv1.chrysalis_intel',
        # 'SMS_Ln5_P768x1.ne64pg2_ne64pg2.F2010-SCREAMv1.chrysalis_intel',
        # 'SMS_Ln5_P192x1.ne32pg2_ne32pg2.F2010-SCREAMv1.chrysalis_intel',
        # 'ERS_Ld5.ne4pg2_oQU480.F2010xx-ZM.chrysalis_intel',
        # 'ERS_D_Ld5.ne4pg2_oQU480.F2010xx-ZM.chrysalis_intel',
        # 'SMS_Ln5_P192x1.ne30pg2_ne30pg2.F2010-SCREAMv1.chrysalis_intel',
        # 'SMS_Ln5_P192x1.ne32pg2_ne32pg2.F2010.chrysalis_intel',
        # 'ERS_Ld5.ne4pg2_oQU480.F2010xx-ZM',
        # 'ERS_Ld3.ne4pg2_oQU480.F2010xx-ZM',
        # 'SMS_Ln9.ne4pg2_oQU480.F2010xx-ZM',
        # 'ERS_Ln9.ne4_ne4.F2000-SCREAMv1-AQP1.chrysalis_intel.eamxx-output-preset-2--eamxx-L72'
        # 'ERS.ne4pg2_ne4pg2.F2010-SCREAMv1.chrysalis_intel.eamxx-prod',
        # 'ERS_Ln9.ne4_ne4.F2000-SCREAMv1-AQP1.chrysalis_intel.eamxx-output-preset-2--eamxx-L72'
        # ]

# # v4 BETA config tests for new suite
# tests = [
#         # "SMS_Ld1.ne4pg2_oQU240.F2010xx-BETA.chrysalis_intel.eamxx-output-preset-1",
#         "SMS_Ld1.ne4pg2_oQU480.F20TRxx-BETA.chrysalis_intel.eamxx-output-preset-1",
#         # "SMS_Ld1.ne4pg2_oQU240.F2010xx-BETA.chrysalis_intel.eamxx-output-preset-1",
#         # "PET_Ld1.ne4pg2_oQU240.F2010xx-BETA.chrysalis_intel",
#         # "PEM_Ld1.ne4pg2_oQU240.F2010xx-BETA.chrysalis_intel",
#         ]


tests = [ 'RCS_Vmct_C16.ne30pg2_ne30pg2.F2010-SCREAMv1.chrysalis_intel.eamxx-perturb' ]

# tests = [ 'SMS_P720.arcticx4v1pg2_ARRM10to60E2r1.WCYCL1850.chrysalis_intel' ]
# tests = [ 'SMS_Ln9_P720.arcticx4v1pg2_ARRM10to60E2r1.WCYCL1850.chrysalis_intel' ]

# tests = [
#         'SMS_D_Ln5.ne4pg2_oQU480.F2010.chrysalis_intel.eam-orodrag_ne4pg2', # from oro drag test suite
#         # 'SMS_Ld1.ne4pg2_oQU480.F2010.chrysalis_intel',
#         # 'SMS_Ld1.ne4pg2_oQU480.F2010.chrysalis_intel.eam-orodrag_ne4pg2',
#         ]

# tests = [ 'SMS_Ln3.ne4pg2_oQU480.F2010-MMF2.chrysalis_intel' ]

# tests = [
#         'ERP_Ln9.ne4pg2_oQU480.WCYCL20TRNS-MMF1.chrysalis_intel.allactive-mmf_fixed_subcycle',
#         # 'ERS_Ln9_P96x1.ne4pg2_ne4pg2.F2010-MMF2.chrysalis_intel',       # PASS?
#         # 'ERS_Ln9_P96x1.ne4pg2_oQU480.F2010-MMF2.chrysalis_intel',       # 
#         # 'SMS_Ln9_P96x1.ne4pg2_oQU480.F2010-MMF2.chrysalis_intel',       # 
#         # 'SMS_D_Ln9_P96x1.ne4pg2_oQU480.F2010-MMF2.chrysalis_intel',     # PASS
#         # 'SMS_Ln5_P1x1.ne4_ne4.FSCM-ARM97-MMF2.chrysalis_intel',         # PASS
#         # 'SMS_D_Ln5_P1x1.ne4_ne4.FSCM-ARM97-MMF2.chrysalis_intel',
#         ]

# tests = ['ERS_Ln9.ne4pg2_ne4pg2.FRCE.chrysalis_intel.eam-cosp_nhtfrq9']
# tests = ['ERS_Ln9.ne4pg2_ne4pg2.F2010.chrysalis_intel.eam-cosp_nhtfrq9']

# tests = ['ERP_Ln9.ne4pg2_oQU480.WCYCL20TRNS-MMF1.chrysalis_intel.allactive-mmf_fixed_subcycle']
# tests = ['ERS_Ln9.ne4pg2_ne4pg2.F2010-MMF1.chrysalis_intel.eam-mmf_crmout']

### non-BFB tests
# tests = ['PGN_P96x1.ne4pg2_ne4pg2.F-MMF1.chrysalis_intel',
#          'TSC_P96x1.ne4pg2_ne4pg2.F-MMF1.chrysalis_intel',
#          'MVK_P96x1.ne4pg2_ne4pg2.F-MMF1.chrysalis_intel',]

#==================================================================================================
#==================================================================================================
if debug_script : verbose = True

now = datetime.datetime.utcnow()
timestamp = '{:%Y-%m-%d_%H%M%S}'.format(now)

print('\n'+timestamp+'')

# case_dir = home+'/E3SM/test_cases/'+timestamp
case_dir = f'{test_root}/{timestamp}'

if generate : case_dir = case_dir+'_baseline'

for test in tests :

    if not os.path.exists(case_dir) : os.makedirs(case_dir)
    log_file = f'{case_dir}/{timestamp}.{test}.log'
    
    cmd = f'PYTHONUNBUFFERED=1 nohup {src_dir}/cime/scripts/create_test {test}'
    cmd += f' --test-root {case_dir}'
    cmd += f' --output-root {case_dir} '
    cmd += f' --project {project}'
    cmd += f' --wait -j2 '   

    if base_root is not None:
        cmd += f' --baseline-root {base_root}'                    

    # cmd +=' --input-dir /lcrc/group/e3sm/data/inputdata'

    if generate : 
        cmd += f' --generate '
        cmd += f' --allow-baseline-overwrite '
        cmd += f' -b {baseline_branch_name} '
    if compare :
        cmd += ' -c '
        cmd += f' -b {baseline_branch_name} '

    # cmd += f' --queue debug --walltime 00:30:00 '
    # cmd += f' --queue regular --walltime 01:00:00 '

    cmd += f'  >& {log_file} &'

    #--------------------------------------------
    # Machine-specific configurations
    #--------------------------------------------
    ### use regular queue for debug run since they need a longer wall clock limit
    # if debug_test :
    #     cmd = cmd+' --queue regular '
    # else :
    #     cmd = cmd+' --queue debug '

    #--------------------------------------------
    #--------------------------------------------

    # print the command for starting the test
    if verbose : print('\n'+cmd+'')

    # submit the test
    if debug_script:
        print(f'\n{clr.RED}debug_script = True -> test will NOT be submitted{clr.END}\n')
    else:
        os.system(cmd)

print()
#==================================================================================================
#==================================================================================================
