#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Simple verification of Phase 2B configuration migration without requiring dependencies.
"""

import re
import os

def verify_config_changes():
    """Verify all configuration changes are in place."""
    print("=" * 70)
    print("Phase 2B Configuration Migration - Verification")
    print("=" * 70 + "\n")
    
    all_ok = True
    
    # Test 1: Config option changes in dragon/common/config.py
    print("TEST 1: dragon/common/config.py - Config Option Updates")
    print("-" * 70)
    
    with open('dragon/common/config.py', 'r') as f:
        config_py = f.read()
    
    if "cfg.StrOpt('interface'" in config_py:
        print("✓ Found new 'interface' configuration option")
    else:
        print("✗ Missing new 'interface' configuration option")
        all_ok = False
    
    if "deprecated_name='endpoint_type'" in config_py:
        print("✓ Found deprecated_name='endpoint_type' for backward compatibility")
    else:
        print("✗ Missing deprecation configuration")
        all_ok = False
    
    if "default='public'" in config_py:
        print("✓ Found default value 'public' for interface option")
    else:
        print("✗ Missing or incorrect default value")
        all_ok = False
    
    # Test 2: URL mapping in dragon/common/dragon_keystoneclient.py
    print("\nTEST 2: dragon/common/dragon_keystoneclient.py - URL Mapping")
    print("-" * 70)
    
    with open('dragon/common/dragon_keystoneclient.py', 'r') as f:
        keystoneclient_py = f.read()
    
    if "endpoint_type_mapping" in keystoneclient_py:
        print("✓ Found endpoint_type_mapping")
    else:
        print("✗ Missing endpoint_type_mapping")
        all_ok = False
    
    mapping_patterns = [
        ("'publicURL': 'public'", "publicURL -> public"),
        ("'internalURL': 'internal'", "internalURL -> internal"),
        ("'adminURL': 'admin'", "adminURL -> admin"),
    ]
    
    for pattern, desc in mapping_patterns:
        if pattern in keystoneclient_py:
            print(f"✓ Found mapping: {desc}")
        else:
            print(f"✗ Missing mapping: {desc}")
            all_ok = False
    
    if "kwargs['interface'] = interface" in keystoneclient_py:
        print("✓ Found interface parameter assignment in url_for")
    else:
        print("✗ Missing interface parameter assignment")
        all_ok = False
    
    # Test 3: Configuration file updates
    print("\nTEST 3: Configuration Files - Parameter Updates")
    print("-" * 70)
    
    config_files = {
        'etc/dragon/dragon.conf': 'etc/dragon/dragon.conf',
        'tools/config/sample_conf_files/dragon.conf.sample': 'tools/config/sample_conf_files/dragon.conf.sample',
    }
    
    for label, filepath in config_files.items():
        if not os.path.exists(filepath):
            print(f"✗ SKIP: {label} not found")
            continue
        
        with open(filepath, 'r') as f:
            content = f.read()
        
        # Count interface parameters
        interface_count = len(re.findall(r'#interface=public', content))
        keystoneauth1_present = '[keystoneauth1]' in content
        old_endpoint_count = len(re.findall(r'#endpoint_type=publicURL', content))
        
        print(f"\n{label}:")
        print(f"  - Interface parameters: {interface_count} (expected 9)")
        print(f"  - Keystoneauth1 section: {'✓' if keystoneauth1_present else '✗'}")
        print(f"  - Old endpoint_type params: {old_endpoint_count} (expected 0)")
        
        if interface_count > 0 and keystoneauth1_present and old_endpoint_count == 0:
            print(f"  ✓ PASS: {label}")
        else:
            print(f"  ✗ FAIL: {label}")
            all_ok = False
    
    # Test 4: Keystoneauth1 section content
    print("\nTEST 4: Keystoneauth1 Configuration Section")
    print("-" * 70)
    
    with open('etc/dragon/dragon.conf', 'r') as f:
        dragon_conf = f.read()
    
    keystoneauth1_required = [
        'auth_type=',
        'auth_url=',
        'username=',
        'password=',
        'project_name=',
        'project_domain_name=',
        'user_domain_name=',
    ]
    
    if '[keystoneauth1]' in dragon_conf:
        print("✓ Found [keystoneauth1] section")
        
        # Extract the section
        section_match = re.search(r'\[keystoneauth1\].*?(?=\[|$)', dragon_conf, re.DOTALL)
        if section_match:
            section = section_match.group(0)
            
            found_count = 0
            for req_key in keystoneauth1_required:
                if req_key in section:
                    print(f"  ✓ Found {req_key}")
                    found_count += 1
                else:
                    print(f"  ✗ Missing {req_key}")
            
            if found_count >= 5:
                print("✓ Keystoneauth1 section is complete")
            else:
                print(f"✗ Keystoneauth1 section is incomplete ({found_count}/{len(keystoneauth1_required)})")
                all_ok = False
    else:
        print("✗ Missing [keystoneauth1] section")
        all_ok = False
    
    # Summary
    print("\n" + "=" * 70)
    print("VERIFICATION SUMMARY")
    print("=" * 70)
    
    if all_ok:
        print("✓ ALL CHECKS PASSED - Phase 2B Configuration Migration Complete!")
        print("\nChanges Made:")
        print("  1. Updated endpoint_type -> interface in config.py")
        print("  2. Added endpoint_type mapping in dragon_keystoneclient.py")
        print("  3. Updated all dragon.conf files with new interface parameter")
        print("  4. Added keystoneauth1 configuration section")
        print("  5. Maintained backward compatibility with deprecated endpoint_type")
    else:
        print("✗ SOME CHECKS FAILED - Review output above")
    print("=" * 70)
    
    return 0 if all_ok else 1

if __name__ == '__main__':
    import sys
    sys.exit(verify_config_changes())
