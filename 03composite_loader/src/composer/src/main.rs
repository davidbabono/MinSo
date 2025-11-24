extern crate toml;
#[macro_use]
extern crate serde_derive;
extern crate itertools;
extern crate tar;
extern crate xmas_elf;
extern crate petgraph;

mod address_assignment;
mod build;
mod compobject;
mod cossystem;
mod initargs;
mod invocations;
mod passes;
mod pipe;
mod properties;
mod resources;
mod symbols;
mod syshelpers;
mod tot_order;
mod graph;

use address_assignment::AddressAssignmentx86_64;
use build::DefaultBuilder;
use compobject::{Constructor, ElfObject};
use cossystem::SystemSpec;
use initargs::Parameters;
use invocations::Invocations;
use passes::{BuildState, ComponentId, SystemState, Transition, TransitionIter};
use properties::CompProperties;
use resources::ResAssignPass;
use std::env;
use std::fs;
use std::fs::OpenOptions;
use std::io::Write;
use tot_order::CompTotOrd;
use graph::Graph;

pub fn exec() -> Result<(), String> {
    let mut args = env::args();
    let program_name = args.next();

    let arg1 = args.next();
    let arg2 = args.next();
    let arg3 = args.next();

    if None == arg1 || None == arg2 {
        return Err(format!(
            "usage: {} <sysspec>.toml <buildname>",
            program_name.unwrap()
        ));
    }

    let is_rebuild = match arg3 {
        Some(ref val) if val == "REBUILD" => true,
        Some(_) => return Err(format!("Invalid third argument. Expected 'REBUILD'.")),
        None => false,
    };

    let mut sys = SystemState::new(arg1.unwrap());
    let mut build = DefaultBuilder::new();
    build.initialize(&arg2.unwrap(), is_rebuild, &sys)?;

    sys.add_parsed(SystemSpec::transition(&sys, &mut build)?);
    sys.add_named(CompTotOrd::transition(&sys, &mut build)?);
    sys.add_address_assign(AddressAssignmentx86_64::transition(&sys, &mut build)?);
    sys.add_properties(CompProperties::transition(&sys, &mut build)?);
    sys.add_restbls(ResAssignPass::transition(&sys, &mut build)?);

    // process these in reverse order of dependencies (e.g. booter last)
    let reverse_ids: Vec<ComponentId> = sys
        .get_named()
        .ids()
        .iter()
        .map(|(k, _)| k.clone())
        .rev()
        .collect();

    let llbooter_id = reverse_ids
        .last()
        .expect("no components found")
        .clone();

    let mut python_inputs: Vec<String> = Vec::new();

    for c_id in reverse_ids.iter() {
        if c_id != &llbooter_id {
            sys.add_params_iter(&c_id, Parameters::transition_iter(c_id, &sys, &mut build)?);
            sys.add_objs_iter(&c_id, ElfObject::transition_iter(c_id, &sys, &mut build)?);
            sys.add_invs_iter(&c_id, Invocations::transition_iter(c_id, &sys, &mut build)?);
            let elf_path = build.comp_obj_path(&c_id, &sys)?;
            python_inputs.push(elf_path);
        }
    }

    //fully static build llbooter and kernel
    build.set_rebuild(false);

    sys.add_params_iter(&llbooter_id, Parameters::transition_iter(&llbooter_id, &sys, &mut build)?);

    let p = sys.get_param_id(&llbooter_id);
    let args_file = p.param_prog();

    let mut cmd = std::process::Command::new("python3");
    cmd.arg("tools/offline_relocation_generator.py");
    for p in &python_inputs { cmd.arg(p); }

    let out = cmd.output().map_err(|e| format!("spawn python: {e}"))?;
    if !out.status.success() {
        return Err(format!("reloc generator failed: {}", String::from_utf8_lossy(&out.stderr)));
    }

    let args_dir  = std::path::Path::new(&args_file).parent().unwrap().to_path_buf();
    let inc_path  = args_dir.join("symbol_reloc.inc");
    fs::write(&inc_path, &out.stdout)
        .map_err(|e| format!("write {}: {e}", inc_path.display()))?;

    let mut f = std::fs::OpenOptions::new()
        .append(true)
        .open(&args_file)
        .map_err(|e| format!("open {}: {e}", args_file))?;

    write!(f, "\n#include \"symbol_reloc.inc\"\n")
        .map_err(|e| format!("append include to {}: {e}", args_file))?;

    sys.add_objs_iter(&llbooter_id,    ElfObject::transition_iter(&llbooter_id, &sys, &mut build)?);
    sys.add_invs_iter(&llbooter_id,    Invocations::transition_iter(&llbooter_id, &sys, &mut build)?);

    sys.add_constructor(Constructor::transition(&sys, &mut build)?);
    sys.add_graph(Graph::transition(&sys, &mut build)?);

    println!(
        "System object generated:\n\t{}",
        sys.get_constructor().image_path()
    );

    Ok(())
}

pub fn main() -> () {
    if let Err(e) = exec() {
        println!("{}", e);
    }
}
