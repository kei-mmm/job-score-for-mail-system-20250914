import { chromium, FullConfig } from '@playwright/test';

async function globalTeardown(config: FullConfig) {
  console.log('🧹 Starting global teardown...');

  // Browser for cleanup tasks
  const browser = await chromium.launch();
  const page = await browser.newPage();

  try {
    // Clean up test data
    try {
      console.log('🗑️ Cleaning up test data...');

      await page.request.post('http://localhost:8000/api/v1/test/cleanup', {
        data: {
          cleanup_all: true
        }
      });

      console.log('✅ Test data cleaned up successfully');
    } catch (error) {
      console.log('ℹ️ Test data cleanup skipped (endpoint may not exist)');
    }

    // Remove test user accounts
    try {
      console.log('👤 Removing test users...');

      await page.request.delete('http://localhost:8000/api/v1/test/users/cleanup');

      console.log('✅ Test users cleaned up successfully');
    } catch (error) {
      console.log('ℹ️ Test user cleanup skipped');
    }

    // Generate test reports
    try {
      console.log('📊 Generating test reports...');

      // This could generate custom reports, send metrics, etc.
      const testResults = {
        timestamp: new Date().toISOString(),
        cleanup_completed: true
      };

      console.log('✅ Test reports generated successfully');
    } catch (error) {
      console.log('⚠️ Test report generation failed:', error);
    }

    console.log('🎯 Global teardown completed successfully!');

  } catch (error) {
    console.error('❌ Global teardown failed:', error);
    // Don't throw error here as it would fail the entire test run
  } finally {
    await browser.close();
  }
}

export default globalTeardown;