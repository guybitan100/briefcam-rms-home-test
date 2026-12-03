// Allure Report 3 (npm package: allure), not the Java-based Allure 2 CLI.
export default {
  name: 'Milestone RMS | Automation Results',
  output: './artifacts/allure-report',
  plugins: {
    awesome: {
      options: {
        reportName: 'Milestone RMS | Automation Results',
        singleFile: true,
        reportLanguage: 'en',
        open: false,
        publish: false,
      },
    },
  },
};
