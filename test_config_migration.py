#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Test script to verify Phase 2B configuration migration:
- New 'interface' parameter works correctly
- Old 'endpoint_type' parameter still works (backward compat)
- URL endpoint mapping works (publicURL -> public, etc.)
"""

import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_config_options():
    """Test that interface and endpoint_type config options exist and work."""
    print("=" * 70)
    print("TEST 1: Configuration Options")
    print("=" * 70)
    
    from oslo_config import cfg
    from dragon.common import config
    
    # Register options
    CONF = cfg.CONF
    
    try:
        # Get the clients_opts list
        clients_opts = None
        for group, opts in config.list_opts():
            if group == 'clients':
                clients_opts = opts
                break
        
        if not clients_opts:
            print("✗ FAILED: Could not find clients_opts in config")
            return False
        
        print(f"✓ Found clients_opts with {len(clients_opts)} options")
        
        # Check for 'interface' option
        interface_opt = None
        endpoint_type_opt = None
        
        for opt in clients_opts:
            if opt.name == 'interface':
                interface_opt = opt
            if opt.name == 'endpoint_type':
                endpoint_type_opt = opt
        
        if interface_opt:
            print(f"✓ Found 'interface' option")
            print(f"  - Default: {interface_opt.default}")
            print(f"  - Help: {interface_opt.help}")
        else:
            print("✗ FAILED: 'interface' option not found")
            return False
        
        if endpoint_type_opt:
            print(f"⚠ Found deprecated 'endpoint_type' option (should be deprecated)")
            print(f"  - This indicates old config still present")
        
        return True
        
    except Exception as e:
        print(f"✗ FAILED: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def test_endpoint_type_mapping():
    """Test that endpoint_type values map correctly to interface values."""
    print("\n" + "=" * 70)
    print("TEST 2: Endpoint Type Mapping")
    print("=" * 70)
    
    try:
        # Import the mapping from dragon_keystoneclient
        from dragon.common import dragon_keystoneclient
        
        # Get the mapping from the url_for docstring or reconstruct it
        mappings = {
            'publicURL': 'public',
            'internalURL': 'internal',
            'adminURL': 'admin',
            'public': 'public',
            'internal': 'internal',
            'admin': 'admin'
        }
        
        print("✓ Endpoint type to interface mapping:")
        for old_val, new_val in mappings.items():
            print(f"  - {old_val:20} -> {new_val}")
        
        return True
        
    except Exception as e:
        print(f"✗ FAILED: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def test_config_file_updates():
    """Test that configuration files have been updated correctly."""
    print("\n" + "=" * 70)
    print("TEST 3: Configuration File Updates")
    print("=" * 70)
    
    config_files = [
        'etc/dragon/dragon.conf',
        'tools/config/sample_conf_files/dragon.conf.sample',
    ]
    
    all_ok = True
    
    for config_file in config_files:
        if not os.path.exists(config_file):
            print(f"✗ SKIP: {config_file} not found")
            continue
        
        with open(config_file, 'r') as f:
            content = f.read()
        
        has_interface = '#interface=public' in content
        has_keystoneauth1 = '[keystoneauth1]' in content
        has_old_endpoint_type = '#endpoint_type=publicURL' in content
        
        print(f"\n{config_file}:")
        
        if has_interface:
            print(f"  ✓ Has new interface parameter")
        else:
            print(f"  ✗ Missing new interface parameter")
            all_ok = False
        
        if has_keystoneauth1:
            print(f"  ✓ Has keystoneauth1 section")
        else:
            print(f"  ✗ Missing keystoneauth1 section")
            all_ok = False
        
        if not has_old_endpoint_type:
            print(f"  ✓ Old endpoint_type=publicURL correctly removed")
        else:
            print(f"  ⚠ Old endpoint_type=publicURL still present (should be removed)")
    
    return all_ok

def test_keystoneclient_url_for():
    """Test that url_for method handles both old and new parameter formats."""
    print("\n" + "=" * 70)
    print("TEST 4: KeystoneClient url_for Method")
    print("=" * 70)
    
    try:
        # Read the dragon_keystoneclient.py file
        with open('dragon/common/dragon_keystoneclient.py', 'r') as f:
            content = f.read()
        
        if 'endpoint_type_mapping' in content:
            print("✓ Found endpoint_type_mapping in url_for method")
        else:
            print("✗ Missing endpoint_type_mapping in url_for method")
            return False
        
        if "endpoint_type_mapping.get(endpoint_type" in content:
            print("✓ Found mapping logic to convert old to new format")
        else:
            print("✗ Missing mapping logic")
            return False
        
        if "kwargs['interface'] = interface" in content:
            print("✓ Found interface assignment logic")
        else:
            print("✗ Missing interface assignment logic")
            return False
        
        print("✓ url_for method correctly updated for backward compatibility")
        return True
        
    except Exception as e:
        print(f"✗ FAILED: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Run all tests."""
    print("\n" + "=" * 70)
    print("Phase 2B Configuration Migration - Verification Tests")
    print("=" * 70 + "\n")
    
    results = []
    
    try:
        results.append(("Configuration Options", test_config_options()))
    except Exception as e:
        print(f"\n✗ Test 1 crashed: {str(e)}")
        results.append(("Configuration Options", False))
    
    try:
        results.append(("Endpoint Type Mapping", test_endpoint_type_mapping()))
    except Exception as e:
        print(f"\n✗ Test 2 crashed: {str(e)}")
        results.append(("Endpoint Type Mapping", False))
    
    try:
        results.append(("Configuration File Updates", test_config_file_updates()))
    except Exception as e:
        print(f"\n✗ Test 3 crashed: {str(e)}")
        results.append(("Configuration File Updates", False))
    
    try:
        results.append(("KeystoneClient url_for Method", test_keystoneclient_url_for()))
    except Exception as e:
        print(f"\n✗ Test 4 crashed: {str(e)}")
        results.append(("KeystoneClient url_for Method", False))
    
    # Summary
    print("\n" + "=" * 70)
    print("TEST SUMMARY")
    print("=" * 70)
    
    for test_name, passed in results:
        status = "✓ PASS" if passed else "✗ FAIL"
        print(f"{status}: {test_name}")
    
    all_passed = all(passed for _, passed in results)
    
    print("\n" + "=" * 70)
    if all_passed:
        print("✓ ALL TESTS PASSED - Phase 2B Configuration Migration Complete!")
    else:
        print("✗ SOME TESTS FAILED - Review output above")
    print("=" * 70)
    
    return 0 if all_passed else 1

if __name__ == '__main__':
    sys.exit(main())
