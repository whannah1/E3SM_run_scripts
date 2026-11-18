#!/usr/bin/env python
#---------------------------------------------------------------------------------------------------
class clr:END,RED,GREEN,MAGENTA,CYAN = '\033[0m','\033[31m','\033[32m','\033[35m','\033[36m'
def run_cmd(cmd): print('\n'+clr.GREEN+cmd+clr.END) ; os.system(cmd); return
#---------------------------------------------------------------------------------------------------
opt_list = []
def add_case( **kwargs ):
   case_opts = {}
   for k, val in kwargs.items(): case_opts[k] = val
   opt_list.append(case_opts)
#---------------------------------------------------------------------------------------------------
'''NOTES
EAMxx ZM development v4 - stochastic convection:
  - Plant-Craig (2008) stochastic cloud-base mass flux   => zm::use_stoch_mb
  - stochastic CAPE / DCAPE trigger thresholds (AR(1))   => zm::use_stoch_cape_threshold / zm::use_stoch_dcape_threshold
  (on top of the v3 features: zm::frac_turb_mix, zm::use_rh_scaling_c0)

branch whannah/eamxx/test-zm-stochastic (E3SM_SRC4, a worktree of E3SM_SRC2) was made on Nov 13 2026 using:
=> whannah/eamxx/test-turb-mix-and-autocon-scaling @ 1a6fe3052b (the v3 branch)
=> merge whannah/eamxx/zm-stochastic (off whannah/whannah/eamxx/zm-c0-rh-scaling @ 2b41f6b26c)

nohup python -u run_E3SM.2026.ZM-dev-v4.olcf.py > run_E3SM.2026.ZM-dev-v4.olcf.py.out &
'''
#---------------------------------------------------------------------------------------------------
import os, datetime, subprocess as sp
newcase,config,build,clean,set_run_opts,submit,continue_run = False,False,False,False,False,False,False

acct = 'cli217' # cli115 / cli217
top_dir = os.getenv('HOME')+'/E3SM'
src_dir = f'{top_dir}/E3SM_SRC4' # branch => whannah/eamxx/test-zm-stochastic
scratch_root = '/lustre/orion/cli115/proj-shared/hannah6/e3sm_scratch'
din_loc_root = '/lustre/orion/cli115/world-shared/e3sm/inputdata'

# clean        = True
newcase      = True
config       = True
build        = True
set_run_opts = True
submit       = True
# continue_run = True

# queue = 'debug'  # batch / debug

stop_opt,stop_n,resub,walltime = 'nmonths',6,5*2-1,'2:00:00'  # 6-month ne30 (Frontier max is 2h for <92 nodes)
# stop_opt,stop_n,resub,walltime = 'ndays',2,0,'0:30:00'  # short verification runs
# stop_opt,stop_n,resub,walltime = 'nmonths',1,0,'0:30:00'  # 1-month screening runs
# stop_opt,stop_n,resub,walltime = 'nmonths',6,0,'2:00:00'  # single 6-month segment
#---------------------------------------------------------------------------------------------------
kwargs_ne4    = ({'num_nodes':1,  'grid':'ne4pg2_oQU480'})
kwargs_ne30   = ({'num_nodes':4,  'grid':'ne30pg2_ne30pg2'})
kwargs_ne256  = ({'num_nodes':128,'grid':'ne256pg2_ne256pg2'})

# same base setup as v3 (run_E3SM.2026.ZM-dev-v3.olcf.py)
kwargs_common = {'prefix':'2026-ZM-DEV-04','compset':'F2010xx-ZM-CICE'}

'''
stochastic parameters (all off by default):
  stoch_seed                = 0      # user seed for all random draws
  use_stoch_mb              = false  # Plant-Craig stochastic cloud-base mass flux
  stoch_mb_mean_cloud_flux  = 1e7    # <m> mean mass flux of one cloud [kg/s] (Wang et al. 2021 paper value)
  stoch_mb_hold_time        = 0      # hold random numbers fixed for this long [s] (Wang et al. used 3 days)
  use_stoch_cape_threshold  = false  # per-column CAPE threshold, uniform in [min,max], AR(1) memory
  stoch_cape_thresh_min/max = cape_threshold
  stoch_cape_thresh_tau     = 0      # AR(1) memory [s] (0 = white noise)
  use_stoch_dcape_threshold = false  # same, for the DCAPE threshold [J/kg/s]

PC08 noise: M/<M> has mean 1 and variance 2/<N>, with <N> = <M>*area/<m>.
At ne30pg2 (area ~ 1.2e10 m2) and <m>=1e7, <N> ~ 10-60 for typical ZM mass
fluxes, i.e. a 20-45% std dev. Raise <m> for stronger noise.
'''
#---------------------------------------------------------------------------------------------------
# Verification runs (2 days) - compile check, bfb when off, and a quick look at the new diagnostics
# STC0: all stochastic options off, same config as v3 case "ftm_5e-5.rhc0_T"
#       => day-1 output.1da should match that case bit-for-bit (compare with cprnc)
# STC1: everything on, including the DCAPE threshold, to exercise all code paths
# Restart (ERS) and decomposition (PEM) checks are done with create_test - see notes_zm_stochastic.md
#---------------------------------------------------------------------------------------------------
# (done 2026-11-13 - STC0 bfb vs v3, STC1 ok, ERS/PEM pass)
# add_case(**kwargs_common,**kwargs_ne30, ftm=5e-5, rhc0=True, test='STC0')
# add_case(**kwargs_common,**kwargs_ne30, ftm=5e-5, rhc0=True, test='STC1',
#          smb=True, sct=True, sctmin=0, sctmax=400, scttau=6*3600,
#          sdt=True, sdtmin=0, sdtmax=1e-3, sdttau=6*3600)

#---------------------------------------------------------------------------------------------------
# Production matrix (5-year ne30), ftm=5e-5. DCAPE threshold not used (same sensitivity as CAPE threshold).
# Controls are the v3 cases E3SM.2026-ZM-DEV-03.ne30pg2.ftm_5e-5[.rhc0_T] (STC0 showed v4 is bfb with v3 when off)
#---------------------------------------------------------------------------------------------------
ftm_v4 = 5e-5
stoch_mb  = dict(smb=True)                                        # <m> = 1e7 kg/s, new draw each step
stoch_cth = dict(sct=True, sctmin=0, sctmax=100, scttau=6*3600)   # CAPE threshold U[0,100] J/kg, 6 h memory
# (5-yr runs done 2026-11-15)
# for rhc0 in [False, True]:
#    # add_case(**kwargs_common,**kwargs_ne30, ftm=ftm_v4, rhc0=rhc0)                            # CTL = v3 case
#    add_case(**kwargs_common,**kwargs_ne30, ftm=ftm_v4, rhc0=rhc0, **stoch_mb)                  # SMB
#    add_case(**kwargs_common,**kwargs_ne30, ftm=ftm_v4, rhc0=rhc0, **stoch_cth)                 # SCT
#    add_case(**kwargs_common,**kwargs_ne30, ftm=ftm_v4, rhc0=rhc0, **stoch_mb, **stoch_cth)     # SMB_SCT

#---------------------------------------------------------------------------------------------------
# 1-month screening (2026-11-15): wide stochastic CAPE threshold applied to the trigger only
# (sctc=False => closure uses the deterministic cape_threshold=0), with a shorter ZM adjustment
# time scale to compensate. Goal: match the tropical ZM precip fraction of the v3 rhc0_T control.
#---------------------------------------------------------------------------------------------------
# for sctmax in [400, 600]:
#    for tau in [3600, 1800, 1200]:
#       add_case(**kwargs_common,**kwargs_ne30, test='SCR', ftm=ftm_v4, rhc0=True, tau=tau,
#                sct=True, sctmin=0, sctmax=sctmax, scttau=6*3600, sctc=False)
# => chosen: sctmax=400, tau=1800 (ZM frac 0.697 vs CTL 0.725; tau<1800 gives no further recovery)

#---------------------------------------------------------------------------------------------------
# 1-month screening: deterministic trigger-only threshold control for the chosen stochastic case.
# sctmin=sctmax=X makes the "stochastic" threshold a constant X applied to the trigger only
# (closure still uses cape_threshold). Goal: match the activity / ZM frac of sctmax=400,tau=1800.
#---------------------------------------------------------------------------------------------------
# for cth in [100, 200, 300]:
#    add_case(**kwargs_common,**kwargs_ne30, test='SCR', ftm=ftm_v4, rhc0=True, tau=1800,
#             sct=True, sctmin=cth, sctmax=cth, scttau=6*3600, sctc=False)
# => DET 100: ZM frac 0.738 / activ 0.33; DET 200: 0.670 / 0.18 => ~150 matches sctmax=400 (0.697 / 0.27)

#---------------------------------------------------------------------------------------------------
# 5-year matched pair (launched 2026-11-16): trigger-only CAPE threshold, tau=1800, rhc0
#   stochastic U[0,400] with 6 h memory  vs  deterministic constant 150
#---------------------------------------------------------------------------------------------------
# (done 2026-11-17)
# add_case(**kwargs_common,**kwargs_ne30, ftm=ftm_v4, rhc0=True, tau=1800,
#          sct=True, sctmin=0,   sctmax=400, scttau=6*3600, sctc=False)
# add_case(**kwargs_common,**kwargs_ne30, ftm=ftm_v4, rhc0=True, tau=1800,
#          sct=True, sctmin=150, sctmax=150, scttau=6*3600, sctc=False)

#---------------------------------------------------------------------------------------------------
# 6-month test (2026-11-17): enhanced c0 aloft (c0_t_cold_fac > 1) to make ZM heating more top heavy
# compare with the first 6 months of the v3 control E3SM.2026-ZM-DEV-03.ne30pg2.ftm_5e-5.rhc0_T
#---------------------------------------------------------------------------------------------------
# (done 2026-11-18: heating shape unchanged, detrained ice down - see notes_zm_stochastic.md)
# add_case(**kwargs_common,**kwargs_ne30, test='C0T', ftm=ftm_v4, rhc0=True, tc0=True, c0tc=2)

#---------------------------------------------------------------------------------------------------
# 5-year runs for the c0 scaling write-up (launched 2026-11-18): tc0 on its own, no ftm, no rhc0
# compare with the v3 cases E3SM.2026-ZM-DEV-03.ne30pg2 (CTL) and .rhc0_T (v4 is bfb with v3 when off)
#---------------------------------------------------------------------------------------------------
add_case(**kwargs_common,**kwargs_ne30, tc0=True, c0tc=0.4)   # c0 reduced aloft
add_case(**kwargs_common,**kwargs_ne30, tc0=True, c0tc=2)     # c0 enhanced aloft

#---------------------------------------------------------------------------------------------------
# short option names for ZM parameters => zm::<param>
zm_param_map = {}
zm_param_map['tau']   = 'tau'                 # convective adjustment time scale [s]       (default 3600)
zm_param_map['dmpdz'] = 'dmpdz'               # fractional mass entrainment rate [1/m]     (default -0.7e-3)
zm_param_map['ftm']   = 'frac_turb_mix'       # updraft turb. frac. mixing rate [1/m]      (default 0.0) - NEW
zm_param_map['alfa']  = 'alfa'                # max downdraft mass flux fraction           (default 0.14)
zm_param_map['ke']    = 'ke'                  # evaporation efficiency                     (default 2.5e-6)
zm_param_map['c0l']   = 'c0_lnd'              # autoconversion coefficient over land       (default 0.002)
zm_param_map['c0o']   = 'c0_ocn'              # autoconversion coefficient over ocean      (default 0.002)
zm_param_map['tpf']   = 'tpert_fac'           # temperature perturbation factor            (default 2.0)
zm_param_map['tka']   = 'tiedke_add'          # temperature perturbation                   (default 0.8)
zm_param_map['cape']  = 'cape_threshold'      # CAPE threshold [J/kg]                      (default 0)
zm_param_map['dcape'] = 'dcape_threshold'     # DCAPE threshold [J/kg/s]                   (default 0)
zm_param_map['upl']   = 'upper_limit_pref'    # upper pressure limit for convection [Pa]   (default 40e2)
zm_param_map['cda']   = 'clos_dyn_adj'        # dynamic closure adjustment                 (default false)
zm_param_map['ncin']  = 'num_cin'             # num of neg buoyancy regions allowed        (default 1)
zm_param_map['trgd']  = 'trig_dcape'          # DCAPE trigger                              (default true)
zm_param_map['trgu']  = 'trig_ull'            # ULL mode                                   (default true)
zm_param_map['mcsp']  = 'mcsp_enabled'        # enable MCSP                                (default true)
zm_param_map['mtc']   = 'mcsp_t_coeff'        # MCSP temperature coefficient               (default 0.3)
zm_param_map['mqc']   = 'mcsp_q_coeff'        # MCSP humidity coefficient                  (default 0.0)
zm_param_map['mmc']   = 'mcsp_mom_coeff'      # MCSP momentum coefficient                  (default 0.0)
zm_param_map['mfs']   = 'mcsp_use_full_shear' # MCSP use full shear vector                 (default false)
# autoconversion (c0) scaling - NEW
zm_param_map['rhc0']  = 'use_rh_scaling_c0'   # scale c0 by column saturation fraction     (default false)
zm_param_map['tc0']   = 'use_temp_scaling_c0' # scale c0 by environmental temperature      (default false)
zm_param_map['c0rm']  = 'c0_rh_min'           # c0 factor at or below c0_sf_lo             (default 0.25)
zm_param_map['sflo']  = 'c0_sf_lo'            # sat. frac. where the ramp starts           (default 0.5)
zm_param_map['sfhi']  = 'c0_sf_hi'            # sat. frac. where the ramp ends             (default 0.85)
zm_param_map['sfpb']  = 'c0_sf_p_bot'         # bottom of sat. frac. layer [Pa]            (default 850e2)
zm_param_map['sfpt']  = 'c0_sf_p_top'         # top of sat. frac. layer [Pa]               (default 300e2)
zm_param_map['c0tl']  = 'c0_t_lo'             # T at or below which c0_t_min_frac is used  (default 253.15)
zm_param_map['c0th']  = 'c0_t_hi'             # T at or above which the factor is 1        (default 273.15)
zm_param_map['c0tc']  = 'c0_t_cold_fac'       # c0 factor at or below c0_t_lo (>1 enhances) (default 0.4)
# stochastic convection - NEW (v4)
zm_param_map['seed']  = 'stoch_seed'                # seed for all stochastic draws          (default 0)
zm_param_map['smb']   = 'use_stoch_mb'              # PC08 stochastic cloud-base mass flux   (default false)
zm_param_map['smbm']  = 'stoch_mb_mean_cloud_flux'  # mean mass flux of one cloud [kg/s]     (default 1e7)
zm_param_map['smbh']  = 'stoch_mb_hold_time'        # hold random numbers for this long [s]  (default 0)
zm_param_map['sct']   = 'use_stoch_cape_threshold'  # stochastic CAPE threshold              (default false)
zm_param_map['sctmin']= 'stoch_cape_thresh_min'     # CAPE threshold lower bound [J/kg]      (default cape_threshold)
zm_param_map['sctmax']= 'stoch_cape_thresh_max'     # CAPE threshold upper bound [J/kg]      (default cape_threshold)
zm_param_map['scttau']= 'stoch_cape_thresh_tau'     # CAPE threshold AR(1) memory [s]        (default 0)
zm_param_map['sctc']  = 'stoch_cape_thresh_closure' # use stoch. CAPE threshold in closure    (default true)
zm_param_map['sdt']   = 'use_stoch_dcape_threshold' # stochastic DCAPE threshold             (default false)
zm_param_map['sdtmin']= 'stoch_dcape_thresh_min'    # DCAPE threshold lower bound [J/kg/s]   (default dcape_threshold)
zm_param_map['sdtmax']= 'stoch_dcape_thresh_max'    # DCAPE threshold upper bound [J/kg/s]   (default dcape_threshold)
zm_param_map['sdttau']= 'stoch_dcape_thresh_tau'    # DCAPE threshold AR(1) memory [s]       (default 0)

# non-ZM case options that are allowed in add_case()
other_opts = ['prefix','compset','grid','num_nodes','debug','test']
#---------------------------------------------------------------------------------------------------
def get_grid_name(opts): return opts['grid'].split('_')[0]
#---------------------------------------------------------------------------------------------------
def check_opts(opts):
   for key in opts:
      if key not in zm_param_map and key not in other_opts:
         raise ValueError(f'unknown case option: {key}')
   if 'num_nodes' not in opts: raise ValueError('you must specify num_nodes!')
#---------------------------------------------------------------------------------------------------
def get_case_name(opts):
   case_list = ['E3SM']
   for key,val in opts.items():
      if key in ['prefix']:      case_list.append(val)
      elif key in ['test']:      case_list.append(val)
      elif key in ['grid']:      case_list.append(get_grid_name(opts))
      elif key in ['compset']:   continue
      elif key in ['debug']:     continue
      elif key in ['num_nodes']: continue
      elif isinstance(val, bool):
         case_list.append(f'{key}_{"T" if val else "F"}')
      elif isinstance(val, str):
         case_list.append(f'{key}_{val}')
      else:
         case_list.append(f'{key}_{val:g}')
   if opts.get('debug',False): case_list.append('debug')
   case = '.'.join(case_list)
   # clean up the exponential numbers in the case name
   for i in range(1,9+1): case = case.replace(f'e+0{i}',f'e{i}')
   for i in range(1,9+1): case = case.replace(f'e-0{i}',f'e-{i}')
   return case
#---------------------------------------------------------------------------------------------------
def main(opts):

   check_opts(opts)

   case = get_case_name(opts)

   print(f'\n  case : {case}\n')
   #------------------------------------------------------------------------------------------------
   # return
   #------------------------------------------------------------------------------------------------
   print(f' clean        : {clean}')
   print(f' newcase      : {newcase}')
   print(f' config       : {config}')
   print(f' build        : {build}')
   print(f' set_run_opts : {set_run_opts}')
   print(f' submit       : {submit}')
   print(f' continue_run : {continue_run}')
   #------------------------------------------------------------------------------------------------
   machine,compiler = 'frontier','craygnu-mphipcc'
   max_mpi_per_node = 8
   atm_ntasks = max_mpi_per_node*opts['num_nodes']
   case_root = f'{scratch_root}/{case}'
   #------------------------------------------------------------------------------------------------
   # Create new case
   if newcase :
      if os.path.isdir(case_root): exit(f'\n{clr.RED}This case already exists!{clr.END}\n')
      cmd = f'{src_dir}/cime/scripts/create_newcase --case {case} --project {acct}'
      cmd += f' --output-root {case_root} --script-root {case_root}/case_scripts'
      cmd += f' --compset {opts["compset"]} --res {opts["grid"]} --handle-preexisting-dirs u'
      cmd += f' --pecount {atm_ntasks}x1 --machine={machine} --compiler={compiler} '
      run_cmd(cmd)
      # Copy this run script into the case directory
      timestamp = datetime.datetime.now().strftime('%Y-%m-%d.%H%M%S')
      run_cmd(f'cp {os.path.realpath(__file__)} {case_root}/run_script.{timestamp}.py')
   #------------------------------------------------------------------------------------------------
   os.chdir(f'{case_root}/case_scripts')
   #------------------------------------------------------------------------------------------------
   if config :
      run_cmd(f'./xmlchange EXEROOT={case_root}/bld ')
      run_cmd(f'./xmlchange RUNDIR={case_root}/run ')
      if opts.get('debug',False): run_cmd('./xmlchange --file env_build.xml --id DEBUG --val TRUE ')
      if clean : run_cmd('./case.setup --clean')
      run_cmd('./case.setup --reset')
   #------------------------------------------------------------------------------------------------
   if build :
      if clean : run_cmd('./case.build --clean')
      run_cmd('./case.build --clean ice')
      run_cmd('./case.build')
   #------------------------------------------------------------------------------------------------
   if set_run_opts:
      run_cmd(f'./xmlchange SCREAM_ATMCHANGE_BUFFER=""') # reset the buffer
      #-------------------------------------------------------------------------
      # enable split-form (not used in the Chrysalis base setup)
      run_cmd(f'./atmchange -b theta_advect_form=2')
      run_cmd(f'./atmchange -b pgrad_correction=0')
      #-------------------------------------------------------------------------
      # ZM parameters
      for key,param in zm_param_map.items():
         if opts.get(key) is not None:
            val = opts[key]
            if isinstance(val,bool): val = 'true' if val else 'false'
            run_cmd(f'./atmchange -b zm::{param}={val}')
      #-------------------------------------------------------------------------
      # run_cmd(f'./atmchange -b physics::zm::compute_tendencies=T_mid,qv,horiz_winds')
      run_cmd(f'./atmchange -b physics::zm::compute_tendencies=T_mid,qv')
      #-------------------------------------------------------------------------
      hist_file_list = []
      def add_hist_file(hist_file,txt):
         file=open(hist_file,'w'); file.write(txt); file.close()
         hist_file_list.append(hist_file)
      #-------------------------------------------------------------------------
      add_hist_file('output_121hr.yaml', get_hist_opts_121hr(opts) )
      add_hist_file('output_1ma.yaml', get_hist_opts_1ma(opts) )
      add_hist_file('output_1da.yaml', get_hist_opts_1da(opts) )
      hist_file_list_str = ','.join(hist_file_list)
      run_cmd(f'./atmchange -b scorpio::output_yaml_files="{hist_file_list_str}"')
   #------------------------------------------------------------------------------------------------
   if submit :
      #-------------------------------------------------------------------------
      if 'stop_opt' in globals(): run_cmd(f'./xmlchange STOP_OPTION={stop_opt}')
      if 'stop_n'   in globals(): run_cmd(f'./xmlchange STOP_N={stop_n}')
      if 'resub'    in globals(): run_cmd(f'./xmlchange RESUBMIT={resub}')
      if 'queue'    in globals(): run_cmd(f'./xmlchange JOB_QUEUE={queue}')
      if 'walltime' in globals(): run_cmd(f'./xmlchange JOB_WALLCLOCK_TIME={walltime}')
      run_cmd(f'./xmlchange CHARGE_ACCOUNT={acct},PROJECT={acct}')
      if     continue_run: run_cmd('./xmlchange --file env_run.xml CONTINUE_RUN=TRUE ')
      if not continue_run: run_cmd('./xmlchange --file env_run.xml CONTINUE_RUN=FALSE ')
      #-------------------------------------------------------------------------
      run_cmd('./case.submit')
   #------------------------------------------------------------------------------------------------
   # Print the case name again
   print(f'\n  case : {case}\n')
#---------------------------------------------------------------------------------------------------
# daily mean output - native grid
def get_hist_opts_1da(opts):
   return f'''
filename_prefix: output.1da
averaging_type: average
max_snapshots_per_file: 30
fields:
   physics_pg2:
      field_names:
         - ps
         - SeaLevelPressure
         # precipitation
         - precip_total_surf_mass_flux
         - precip_liq_surf_mass_flux
         - precip_ice_surf_mass_flux
         - zm_prec
         # water paths
         - VapWaterPath
         - LiqWaterPath
         - IceWaterPath
         - RainWaterPath
         # surface
         - T_2m
         - wind_speed_10m
         - surf_evap
         - surf_sens_flux
         # radiation
         - SW_flux_up_at_model_top := SW_flux_up.isel(lev=0)
         - SW_flux_dn_at_model_top := SW_flux_dn.isel(lev=0)
         - LW_flux_up_at_model_top := LW_flux_up.isel(lev=0)
         # ZM
         - zm_activity
         - zm_c0_sat_frac
         - zm_c0_rh_fac
         # stochastic convection (new)
         - zm_cape_thresh
         - zm_dcape_thresh
         - zm_stoch_mb_fac
         - zm_cape
         - zm_dcape
         # pressure level fields
         - U_at_850hPa := U.interp(p_mid=850,units='hPa')
         - V_at_850hPa := V.interp(p_mid=850,units='hPa')
         - U_at_200hPa := U.interp(p_mid=200,units='hPa')
         - V_at_200hPa := V.interp(p_mid=200,units='hPa')
         - omega_at_500hPa := omega.interp(p_mid=500,units='hPa')
output_control:
   frequency: 1
   frequency_units: ndays
restart:
   force_new_file: true
'''
#---------------------------------------------------------------------------------------------------
# 121-hour instant output - native grid
def get_hist_opts_121hr(opts):
   return f'''
filename_prefix: output.121hr
averaging_type: instant
max_snapshots_per_file: 10
fields:
   physics_pg2:
      field_names:
         - ps
         # precipitation
         - precip_total_surf_mass_flux
         - precip_liq_surf_mass_flux
         - precip_ice_surf_mass_flux
         - zm_prec
         # water paths
         - VapWaterPath
         - LiqWaterPath
         - IceWaterPath
         - RainWaterPath
         # 3D variables
         - T_mid
         - p_mid
         - pseudo_density
         - z_mid
         - RelativeHumidity
         - qv
         - qc
         - qr
         - qi
         - cldfrac_liq
         - cldfrac_ice_for_analysis
         # ZM outputs
         - zm_cape
         - zm_depth
         - zm_activity
         - zm_T_mid_tend
         - zm_qv_tend
         - zm_detr_qc
         - zm_mflx_up
         - zm_detr_qi
         - zm_entr_up
         - zm_detr_up
         - evap_ds_out
         - evap_dq_out
         # c0 scaling diagnostics (new)
         - zm_c0_sat_frac
         - zm_c0_rh_fac
         - zm_c0_eff
         # stochastic convection diagnostics (new)
         - zm_cape_thresh
         - zm_dcape_thresh
         - zm_stoch_mb_fac
         - zm_dcape
output_control:
   frequency: 121
   frequency_units: nhours
restart:
   force_new_file: true
'''
#---------------------------------------------------------------------------------------------------
# monthly mean output - native grid
def get_hist_opts_1ma(opts):
   return f'''
filename_prefix: output.1ma
averaging_type: average
max_snapshots_per_file: 1
fields:
   physics_pg2:
      field_names:
         - ps
         - SeaLevelPressure
         # ---------------------------------------------------------------------
         # precipitation
         - precip_total_surf_mass_flux
         - precip_liq_surf_mass_flux
         - precip_ice_surf_mass_flux
         # ---------------------------------------------------------------------
         # water paths
         - VapWaterPath
         - LiqWaterPath
         - IceWaterPath
         - RainWaterPath
         # ---------------------------------------------------------------------
         # radiation
         - SW_flux_up_at_model_top := SW_flux_up.isel(lev=0)
         - SW_flux_dn_at_model_top := SW_flux_dn.isel(lev=0)
         - LW_flux_up_at_model_top := LW_flux_up.isel(lev=0)
         - SW_flux_up_at_model_bot := SW_flux_up.isel(lev=-1)
         - SW_flux_dn_at_model_bot := SW_flux_dn.isel(lev=-1)
         - LW_flux_up_at_model_bot := LW_flux_up.isel(lev=-1)
         - LW_flux_dn_at_model_bot := LW_flux_dn.isel(lev=-1)
         - LW_clrsky_flux_up_at_model_top := LW_clrsky_flux_up.isel(lev=0)
         - SW_clrsky_flux_up_at_model_top := SW_clrsky_flux_up.isel(lev=0)
         - SW_clrsky_flux_dn_at_model_top := SW_clrsky_flux_dn.isel(lev=0)
         - ShortwaveCloudForcing
         - LongwaveCloudForcing
         # ---------------------------------------------------------------------
         # 3D variables
         - T_mid
         - z_mid
         - U
         - V
         - omega
         - RelativeHumidity
         - qv
         - qc
         - qr
         - qi
         # ---------------------------------------------------------------------
         # misc 2D fields
         - T_2m
         - surf_radiative_T
         - wind_speed_10m
         - surf_sens_flux
         - surf_evap
         - surf_mom_flux
         - cldfrac_liq
         - cldfrac_ice_for_analysis
         - cldfrac_tot_for_analysis
         # ---------------------------------------------------------------------
         # ZM diagnostic fields
         - zm_prec
         - zm_activity
         - zm_cape
         - zm_depth
         - zm_detr_qc
         - zm_detr_qi
         - zm_mflx_up
         - zm_entr_up
         - zm_detr_up
         - zm_mflx_dn
         - zm_entr_dn
         - mcsp_ds_out
         - mcsp_dq_out
         - mcsp_freq
         - mcsp_shear
         - evap_ds_out
         - evap_dq_out
         - zm_T_mid_tend
         - zm_qv_tend
         # c0 scaling diagnostics (new)
         - zm_c0_sat_frac
         - zm_c0_rh_fac
         - zm_c0_eff
         # stochastic convection diagnostics (new)
         - zm_cape_thresh
         - zm_dcape_thresh
         - zm_stoch_mb_fac
output_control:
   frequency: 1
   frequency_units: nmonths
restart:
   force_new_file: true
'''
#---------------------------------------------------------------------------------------------------
if __name__ == '__main__':
   for n in range(len(opt_list)):
      main( opt_list[n] )
#---------------------------------------------------------------------------------------------------
#---------------------------------------------------------------------------------------------------
