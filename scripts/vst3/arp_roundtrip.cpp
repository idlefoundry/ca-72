// Load the shipped wrapper and exercise its CLAP text conversions via IEditController.
#include "pluginterfaces/vst/ivsteditcontroller.h"
#include "pluginterfaces/vst/ivstaudioprocessor.h"
#include "public.sdk/source/vst/hosting/hostclasses.h"
#include "public.sdk/source/vst/hosting/module.h"
#include "public.sdk/source/vst/utility/stringconvert.h"

#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>

using namespace Steinberg;
using namespace Steinberg::Vst;

static void checkMenu(IEditController& controller, const std::string& name,
                      int defaultIndex, const std::vector<std::string>& labels) {
  ParameterInfo info{};
  for (int i = 0; i < controller.getParameterCount(); ++i) {
    if (controller.getParameterInfo(i, info) != kResultOk ||
        StringConvert::convert(info.title) != name)
      continue;

    const int steps = static_cast<int>(labels.size()) - 1;
    if (info.stepCount != steps || !(info.flags & ParameterInfo::kCanAutomate))
      throw std::runtime_error(name + " has incorrect automation metadata");
    if (info.defaultNormalizedValue != double(defaultIndex) / steps)
      throw std::runtime_error(name + " default is off its step");

    for (int index = 0; index <= steps; ++index) {
      const double value = double(index) / steps;
      String128 text{};
      ParamValue parsed = -1;
      if (controller.setParamNormalized(info.id, value) != kResultOk ||
          controller.getParamNormalized(info.id) != value ||
          controller.getParamStringByValue(info.id, value, text) != kResultOk ||
          StringConvert::convert(text) != labels[index] ||
          controller.getParamValueByString(info.id, text, parsed) != kResultOk ||
          parsed != value)
        throw std::runtime_error(name + " failed round trip for " + labels[index]);
    }
    std::cout << name << " passed all " << labels.size() << " choices\n";
    return;
  }
  throw std::runtime_error("Missing " + name);
}

int main(int argc, char** argv) {
  if (argc != 2) {
    std::cerr << "Usage: arp-roundtrip /path/to/CA-72.vst3\n";
    return 1;
  }
  std::string error;
  auto module = VST3::Hosting::Module::create(argv[1], error);
  if (!module) {
    std::cerr << error << '\n';
    return 1;
  }
  auto host = owned(new HostApplication);
  const auto& factory = module->getFactory();
  for (const auto& entry : factory.classInfos()) {
    if (entry.category() != kVstAudioEffectClass)
      continue;
    auto component = factory.createInstance<IComponent>(entry.ID());
    if (!component || component->initialize(host) != kResultOk)
      break;
    FUnknownPtr<IEditController> controller(component);
    try {
      if (!controller)
        throw std::runtime_error("Missing edit controller");
      checkMenu(*controller, "Arp Direction", 0,
                {"UP", "DOWN", "UP/DOWN", "RANDOM", "ORDER", "CONVERGE", "DIVERGE",
                 "LOW UP", "RANDOM ONCE", "DRAWN"});
      checkMenu(*controller, "Arp Rate", 9,
                {"1/2", "1/4 dotted", "1/2 triplet", "1/4", "1/8 dotted", "1/4 triplet",
                 "1/8", "1/16 dotted", "1/8 triplet", "1/16", "1/32 dotted",
                 "1/16 triplet", "1/32", "1/32 triplet"});
    } catch (const std::exception& failure) {
      std::cerr << failure.what() << '\n';
      component->terminate();
      return 1;
    }
    return component->terminate() == kResultOk ? 0 : 1;
  }
  std::cerr << "Could not initialize the instrument\n";
  return 1;
}
