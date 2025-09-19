use clap::Parser;
use serde_json::Value;
use std::fs;
use std::path::Path;

#[cfg(target_os = "windows")]
use std::os::windows::process::CommandExt;
#[cfg(target_os = "windows")]
use winreg::{RegKey, RegValue, HKEY_LOCAL_MACHINE, HKEY_CURRENT_USER};
#[cfg(target_os = "windows")]
use windows_sys::Win32::{
    Foundation::HWND,
    System::Threading::{CREATE_UNICODE_ENVIRONMENT, DETACHED_PROCESS},
    UI::Shell::ShellExecuteW,
};

#[derive(Parser)]
struct Cli {
    #[arg(short, long)]
    command: String,

    #[arg(short, long)]
    plan: Option<String>,
}

fn execute_plan(plan_path: &str) -> Result<(), Box<dyn std::error::Error>> {
    println!("📂 Loading plan from: {}", plan_path);
    if !Path::new(plan_path).exists() {
        return Err(format!("Plan file not found: {}", plan_path).into());
    }

    let content = fs::read_to_string(plan_path)?;
    let plan: Value = serde_json::from_str(&content)?;

    println!("🔧 Executing repair plan");
    println!("📦 Software: {}", plan["software"].as_str().unwrap_or("Unknown"));
    println!("⚠️  Issue: {}", plan["issue"].as_str().unwrap_or("Unknown"));

    if let Some(attempts) = plan["attempts"].as_array() {
        for attempt in attempts {
            let id = attempt["id"].as_u64().unwrap_or(0);
            let desc = attempt["description"].as_str().unwrap_or("No description");
            println!("\n🔄 Attempt {}: {}", id, desc);

            if let Some(actions) = attempt["actions"].as_array() {
                for action in actions {
                    let action_type = action["action_type"].as_str().unwrap_or("");
                    let value = action["value"].as_str().unwrap_or("");

                    match action_type {
                        "command" => run_command(value),
                        "delete_folder" => delete_folder(value),
                        "delete_file" => delete_file(value),
                        "run" => run_program(value, false),
                        "run_as_admin" => run_program(value, true),
                        "registry_add" => add_registry_key(value),
                        "block_internet" => block_internet(value),
                        "service_stop" => stop_service(value),
                        "service_start" => start_service(value),
                        "copy_file" => copy_file(action),
                        _ => println!("  ⚠️  Action type '{}' not implemented", action_type),
                    }
                }
            }
        }
    }

    Ok(())
}

fn run_command(cmd: &str) {
    println!("  💻 Running command: {}", cmd);
    
    #[cfg(target_os = "windows")]
    {
        let output = std::process::Command::new("cmd")
            .args(&["/C", cmd])
            .output();

        match output {
            Ok(o) => {
                if o.status.success() {
                    println!("     ✅ Success");
                    if !o.stdout.is_empty() {
                        println!("     Output: {}", String::from_utf8_lossy(&o.stdout).trim());
                    }
                } else {
                    println!("     ❌ Failed");
                    if !o.stderr.is_empty() {
                        println!("     Error: {}", String::from_utf8_lossy(&o.stderr).trim());
                    }
                }
            }
            Err(e) => println!("     ❌ Error: {}", e),
        }
    }

    #[cfg(not(target_os = "windows"))]
    {
        let output = std::process::Command::new("sh")
            .arg("-c")
            .arg(cmd)
            .output();

        match output {
            Ok(o) => {
                if o.status.success() {
                    println!("     ✅ Success");
                    if !o.stdout.is_empty() {
                        println!("     Output: {}", String::from_utf8_lossy(&o.stdout).trim());
                    }
                } else {
                    println!("     ❌ Failed");
                    if !o.stderr.is_empty() {
                        println!("     Error: {}", String::from_utf8_lossy(&o.stderr).trim());
                    }
                }
            }
            Err(e) => println!("     ❌ Error: {}", e),
        }
    }
}

fn delete_folder(path: &str) {
    let p = Path::new(path);
    if !p.exists() {
        println!("  🗑️  Skipped: Folder not found");
        return;
    }
    if !p.is_dir() {
        println!("  ❌ Not a directory");
        return;
    }
    match fs::remove_dir_all(p) {
        Ok(_) => println!("  ✅ Deleted folder"),
        Err(e) => println!("  ❌ Failed to delete folder: {}", e),
    }
}

fn delete_file(path: &str) {
    let p = Path::new(path);
    if !p.exists() {
        println!("  🗑️  Skipped: File not found");
        return;
    }
    if !p.is_file() {
        println!("  ❌ Not a file");
        return;
    }
    match fs::remove_file(p) {
        Ok(_) => println!("  ✅ Deleted file"),
        Err(e) => println!("  ❌ Failed: {}", e),
    }
}

fn run_program(path: &str, as_admin: bool) {
    println!("  ⚔️  Running: {} (admin={})", path, as_admin);

    #[cfg(target_os = "windows")]
    {
        use std::ptr;
        let op = if as_admin { "runas" } else { "open" };
        let wide_path = to_wstring(path);
        let wide_op = to_wstring(op);

        unsafe {
            let result = ShellExecuteW(
                ptr::null_mut::<HWND>(),
                wide_op.as_ptr(),
                wide_path.as_ptr(),
                ptr::null(),
                ptr::null(),
                1, // SW_SHOWNORMAL
            );
            if result.is_null() {
                println!("     ❌ Failed to launch");
            } else {
                println!("     ✅ Launched successfully");
            }
        }
    }

    #[cfg(not(target_os = "windows"))]
    {
        let cmd = if as_admin {
            format!("pkexec \"{}\"", path)
        } else {
            path.to_string()
        };
        let status = std::process::Command::new("sh").arg("-c").arg(&cmd).status();
        match status {
            Ok(s) if s.success() => println!("     ✅ Success"),
            _ => println!("     ❌ Failed"),
        }
    }
}

fn add_registry_key(_input: &str) {
    #[cfg(target_os = "windows")]
    {
        println!("  🔧 Adding registry key: {}", _input);
        if let Some((key_str, val)) = _input.split_once('=') {
            if let Some((hive_part, subkey)) = key_str.split_once("\\") {
                let (hkey, hive_name) = match hive_part.to_uppercase().as_str() {
                    "HKEY_LOCAL_MACHINE" | "HKLM" => (HKEY_LOCAL_MACHINE, "HKLM"),
                    "HKEY_CURRENT_USER" | "HKCU" => (HKEY_CURRENT_USER, "HKCU"),
                    _ => {
                        println!("     ❌ Unsupported hive: {}", hive_part);
                        return;
                    }
                };

                let root = RegKey::predef(hkey);
                match root.create_subkey(subkey) {
                    Ok((subkey_handle, _)) => {
                        subkey_handle.set_value("", &val).ok();
                        println!("     ✅ Set [{}\\{}] = {}", hive_name, subkey, val);
                    }
                    Err(e) => println!("     ❌ Failed to create key: {}", e),
                }
            }
        }
    }
    #[cfg(not(target_os = "windows"))]
    {
        println!("  ⚠️  Registry edits not supported on Linux");
    }
}

fn block_internet(executable: &str) {
    #[cfg(target_os = "windows")]
    {
        println!("  🔒 Blocking internet for: {}", executable);
        let rule_name = format!("Block {}", executable.split('\\').last().unwrap_or("App"));
        let ps_cmd = format!(
            r#"New-NetFirewallRule -DisplayName "{}" -Direction Outbound -Program "{}" -Action Block"#,
            rule_name, executable
        );
        let status = std::process::Command::new("powershell")
            .arg("-Command")
            .arg(&ps_cmd)
            .status();

        match status {
            Ok(s) if s.success() => println!("     ✅ Internet blocked via Windows Firewall"),
            _ => println!("     ❌ Failed to set firewall rule"),
        }
    }
    #[cfg(not(target_os = "windows"))]
    {
        println!("  🔒 Blocking internet for: {}", executable);
        let exe_name = Path::new(executable).file_name().and_then(|n| n.to_str()).unwrap_or("app");
        let domains = vec![
            format!("{}.com", exe_name),
            format!("{}.net", exe_name),
            "telemetry.example.com".to_string(), // ✅ Fixed: now owned String
        ];
        for domain in domains {
            let entry = format!("127.0.0.1 {}\n", domain);
            if let Ok(mut hosts) = std::fs::OpenOptions::new().append(true).open("/etc/hosts") {
                let _ = std::io::Write::write_all(&mut hosts, entry.as_bytes());
                println!("     ✅ Blocked: {}", domain);
            }
        }
    }
}

fn stop_service(_name: &str) {
    #[cfg(target_os = "windows")]
    {
        println!("  🛑 Stopping service: {}", _name);
        let status = std::process::Command::new("sc")
            .arg("stop")
            .arg(_name)
            .status();
        if status.map(|s| s.success()).unwrap_or(false) {
            println!("     ✅ Service stopped");
        } else {
            println!("     ❌ Failed to stop service");
        }
    }
    #[cfg(not(target_os = "windows"))]
    {
        println!("  ⚠️  Service control not available on Linux");
    }
}

fn start_service(_name: &str) {
    #[cfg(target_os = "windows")]
    {
        println!("  ▶️ Starting service: {}", _name);
        let status = std::process::Command::new("sc")
            .arg("start")
            .arg(_name)
            .status();
        if status.map(|s| s.success()).unwrap_or(false) {
            println!("     ✅ Service started");
        } else {
            println!("     ❌ Failed to start service");
        }
    }
    #[cfg(not(target_os = "windows"))]
    {
        println!("  ⚠️  Service control not available on Linux");
    }
}

fn copy_file(action: &Value) {
    let src = action["value"].as_str().unwrap_or("");
    let dest = action["destination"].as_str().unwrap_or("");

    if src.is_empty() || dest.is_empty() {
        println!("  ❌ Missing source or destination");
        return;
    }

    println!("  📁 Copying: {} → {}", src, dest);
    match fs::copy(src, dest) {
        Ok(_) => println!("     ✅ Copied successfully"),
        Err(e) => println!("     ❌ Copy failed: {}", e),
    }
}

// Helper for Windows strings
#[cfg(target_os = "windows")]
fn to_wstring(s: &str) -> Vec<u16> {
    use std::os::windows::ffi::OsStrExt;
    std::ffi::OsStr::new(s).encode_wide().chain(std::iter::once(0)).collect()
}

fn main() {
    let cli = Cli::parse();

    match cli.command.as_str() {
        "execute" => {
            let plan_path = cli.plan.unwrap_or("action_plan.json".to_string());
            if let Err(e) = execute_plan(&plan_path) {
                eprintln!("❌ Execution failed: {}", e);
            } else {
                println!("✅ Execution completed.");
            }
        }
        "status" => println!("✅ Rust executor ready"),
        _ => println!("Unknown command. Use --command execute"),
    }
}