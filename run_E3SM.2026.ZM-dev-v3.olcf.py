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
EAMxx ZM development - test new ZM features:
  - extra turbulent (fractional) mixing of the updraft  => zm::frac_turb_mix
  - humidity / temperature scaling of autoconversion    => zm::use_rh_scaling_c0 / zm::use_temp_scaling_c0

branch whannah/eamxx/test-turb-mix-and-autocon-scaling (E3SM_SRC2) was made on Nov 11 2026 using:
=> master @ 40e2198519 (includes the dexpr output update - "_at_" style names must be expressions)
=> merge origin/whannah/eamxx/zm-add-frac-turb-mix
=> merge whannah/whannah/eamxx/zm-c0-rh-scaling

nohup python -u run_E3SM.2026.ZM-dev-v3.olcf.py > run_E3SM.2026.ZM-dev-v3.olcf.py.out &
'''
#---------------------------------------------------------------------------------------------------
import os, datetime, subprocess as sp
newcase,config,build,clean,set_run_opts,submit,continue_run = False,False,False,False,False,False,False

acct = 'cli217' # cli115 / cli217
top_dir = os.getenv('HOME')+'/E3SM'
src_dir = f'{top_dir}/E3SM_SRC2' # branch => whannah/eamxx/test-turb-mix-and-autocon-scaling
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
# stop_opt,stop_n,resub,walltime = 'nsteps',12,0,'0:30:00' ; queue = 'debug'
#---------------------------------------------------------------------------------------------------
kwargs_ne4    = ({'num_nodes':1,  'grid':'ne4pg2_oQU480'})
kwargs_ne30   = ({'num_nodes':4,  'grid':'ne30pg2_ne30pg2'})
kwargs_ne256  = ({'num_nodes':128,'grid':'ne256pg2_ne256pg2'})

# same base setup as the earlier 6-month Chrysalis runs (run_E3SM.2026.ZM-dev.lcrc.py)
kwargs_common = {'prefix':'2026-ZM-DEV-03','compset':'F2010xx-ZM-CICE'}

'''
Run matrix: ZM turbulent mixing + c0 RH/T scaling (combined branch)
defaults: frac_turb_mix=0.0, use_rh_scaling_c0=false, use_temp_scaling_c0=false
priority if trimming: 1, 2, 3, 5 first. Then 6, then 4.

c0 scaling sub-parameters - left at defaults in every run below:
  c0_rh_min     = 0.25    # RH factor at or below c0_sf_lo
  c0_sf_lo      = 0.5     # column saturation fraction where the RH ramp starts
  c0_sf_hi      = 0.85    # column saturation fraction where the RH ramp ends
  c0_sf_p_bot   = 850e2   # saturation-fraction layer bottom [Pa]
  c0_sf_p_top   = 300e2   # saturation-fraction layer top [Pa]
  c0_t_lo       = 253.15  # T at or below which c0_t_min_frac applies [K]
  c0_t_hi       = 273.15  # T at or above which the T factor is 1 [K]
  c0_t_min_frac = 0.4     # T factor at or below c0_t_lo
'''

add_case(**kwargs_common,**kwargs_ne30)                                # 1 CTL
add_case(**kwargs_common,**kwargs_ne30, ftm=1e-5)                      # 2 TURB
add_case(**kwargs_common,**kwargs_ne30, rhc0=True)                     # 3 C0RH
add_case(**kwargs_common,**kwargs_ne30, rhc0=True, tc0=True)           # 4 C0RHT
add_case(**kwargs_common,**kwargs_ne30, ftm=1e-5, rhc0=True)           # 5 TURB_C0RH (main hypothesis)
add_case(**kwargs_common,**kwargs_ne30, ftm=1e-5, rhc0=True, tc0=True) # 6 TURB_C0RHT

add_case(**kwargs_common,**kwargs_ne30, ftm=1e-4)                      # 2 TURB
add_case(**kwargs_common,**kwargs_ne30, ftm=1e-4, rhc0=True)           # 5 TURB_C0RH (main hypothesis)
add_case(**kwargs_common,**kwargs_ne30, ftm=1e-4, rhc0=True, tc0=True) # 6 TURB_C0RHT

add_case(**kwargs_common,**kwargs_ne30, ftm=5e-5)                      # 2 TURB
add_case(**kwargs_common,**kwargs_ne30, ftm=5e-5, rhc0=True)           # 5 TURB_C0RH (main hypothesis)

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
zm_param_map['c0tm']  = 'c0_t_min_frac'       # c0 factor at or below c0_t_lo              (default 0.4)

# non-ZM case options that are allowed in add_case()
other_opts = ['prefix','compset','grid','num_nodes','debug']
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
         # c0 scaling diagnostics (new)
         - zm_c0_sat_frac
         - zm_c0_rh_fac
         - zm_c0_eff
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
